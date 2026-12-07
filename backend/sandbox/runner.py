"""Isolated code runner. It receives no database credentials or network access."""
import json
import os
import resource
import secrets
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from threading import BoundedSemaphore

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="AI-KLARITY isolated coding runner")
slots = BoundedSemaphore(2)
LANGUAGES = {"python", "javascript", "java", "cpp", "sql"}
MAX_SOURCE = 50_000
MAX_OUTPUT = 16 * 1024
MAX_INPUT = 16 * 1024


class TestCase(BaseModel):
    input: str = Field(max_length=MAX_INPUT)
    expected_output: str = Field(max_length=4096)
    index: int = Field(ge=1, le=50)
    hidden: bool = False


class RunRequest(BaseModel):
    language: str
    source: str = Field(min_length=1, max_length=MAX_SOURCE)
    tests: list[TestCase] = Field(min_length=1, max_length=25)


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (4, 4))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024 * 1024, 8 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))


def _command(language, source_path, workdir, uid):
    if language == "python":
        return ["python3", "-I", str(source_path)]
    if language == "javascript":
        return ["node", "--max-old-space-size=128", str(source_path)]
    if language == "java":
        compiled = _run(["javac", "-J-Xmx128m", str(source_path)], "", workdir, 8, uid)
        if compiled["status"] != "ok":
            return {**compiled, "status": "compile_error"}
        return ["java", "-Xmx128m", "-XX:MaxMetaspaceSize=64m", "-cp", workdir, "Main"]
    if language == "cpp":
        binary = str(Path(workdir) / "solution")
        compiled = _run(["g++", "-std=c++17", "-O2", "-pipe", str(source_path), "-o", binary], "", workdir, 8, uid)
        if compiled["status"] != "ok":
            return {**compiled, "status": "compile_error"}
        return [binary]
    if language == "sql":
        return ["python3", "-I", str(source_path)]
    raise HTTPException(422, "Unsupported language.")


def _kill_job_processes(uid):
    for _ in range(3):
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            try:
                status = Path("/proc", entry, "status").read_text(encoding="ascii")
                uid_line = next(line for line in status.splitlines() if line.startswith("Uid:"))
                if int(uid_line.split()[1]) == uid:
                    os.kill(int(entry), signal.SIGKILL)
            except (OSError, ValueError, StopIteration, ProcessLookupError):
                continue


def _run(command, stdin, workdir, timeout, uid):
    time_file = f"/tmp/kl-time-{uuid.uuid4().hex}"
    timed_command = ["/usr/bin/time", "-f", "%M", "-o", time_file, "--", *command]
    start = time.monotonic()
    process = subprocess.Popen(
        timed_command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        cwd=workdir, env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": workdir, "LANG": "C.UTF-8"},
        user=uid, group=uid, extra_groups=[], preexec_fn=_limits, start_new_session=True,
    )
    assert process.stdin and process.stdout
    try:
        process.stdin.write(stdin.encode("utf-8")); process.stdin.close()
        output = bytearray()
        selector = selectors.DefaultSelector(); selector.register(process.stdout, selectors.EVENT_READ)
        while True:
            remaining = timeout - (time.monotonic() - start)
            if remaining <= 0:
                os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=1)
                return {"status": "timeout", "output": output.decode("utf-8", "replace")[:MAX_OUTPUT], "runtime_ms": int((time.monotonic()-start)*1000), "memory_mb": None}
            ready = selector.select(min(0.05, remaining))
            if ready:
                chunk = os.read(process.stdout.fileno(), 4096)
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > MAX_OUTPUT:
                    os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=1)
                    return {"status": "output_limit", "output": "Program output exceeded the 16 KB limit.", "runtime_ms": int((time.monotonic()-start)*1000), "memory_mb": None}
            elif process.poll() is not None:
                # Drain buffered bytes after exit; select reports EOF as readable.
                continue
        code = process.wait(timeout=1)
        elapsed = int((time.monotonic() - start) * 1000)
        memory = None
        try:
            memory = round(int(Path(time_file).read_text(encoding="ascii").strip()) / 1024, 2)
        except (OSError, ValueError):
            pass
        return {"status": "ok" if code == 0 else "runtime_error", "output": output.decode("utf-8", "replace")[:MAX_OUTPUT], "runtime_ms": elapsed, "memory_mb": memory}
    except BrokenPipeError:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=1)
        return {"status": "runtime_error", "output": "Program could not read the provided input.", "runtime_ms": int((time.monotonic()-start)*1000), "memory_mb": None}
    finally:
        _kill_job_processes(uid)
        process.stdout.close()
        try:
            Path(time_file).unlink(missing_ok=True)
        except OSError:
            pass


def _prepare_sql(workdir):
    return "\n".join([
        "import json, sqlite3, sys",
        "payload=json.load(sys.stdin)",
        'db=sqlite3.connect(":memory:")',
        "for table, columns in payload['tables'].items():",
        "    names=', '.join('\\\"'+column[0].replace('\\\"','')+'\\\" '+column[1] for column in columns)",
        "    safe_table=table.replace('\\\"','')",
        "    db.execute('CREATE TABLE \\\"'+safe_table+'\\\" ('+names+')')",
        "    for row in payload['rows'].get(table, []):",
        "        db.execute('INSERT INTO \\\"'+safe_table+'\\\" VALUES ('+','.join('?' for _ in row)+')', row)",
        "def guard(action, arg1, arg2, db_name, trigger):",
        "    allowed={sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, getattr(sqlite3, 'SQLITE_RECURSIVE', 33)}",
        "    if action == sqlite3.SQLITE_FUNCTION and (arg2 or '').casefold() == 'load_extension': return sqlite3.SQLITE_DENY",
        "    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY",
        "db.set_authorizer(guard)",
        "rows=db.execute(payload['query']).fetchall()",
        "print(json.dumps(rows, separators=(',', ':')))"
    ])


def _clean_workdir(path):
    # The runner container grants only DAC_OVERRIDE/CHOWN so this cleanup can
    # reclaim files even if submitted code changed permissions inside its tempdir.
    for current, dirs, files in os.walk(path, topdown=False):
        try:
            os.chmod(current, 0o700); os.chown(current, 0, 0)
        except OSError:
            pass
        for name in files:
            item = os.path.join(current, name)
            try:
                os.chmod(item, 0o600); os.chown(item, 0, 0)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def _execute(payload: RunRequest):
    language = payload.language.lower()
    if language not in LANGUAGES:
        raise HTTPException(422, "Unsupported language.")
    run_uid = 20000 + secrets.randbelow(40000)
    workdir = tempfile.mkdtemp(prefix="coding-", dir="/tmp")
    os.chmod(workdir, 0o700); os.chown(workdir, run_uid, run_uid)
    try:
        if language == "sql":
            source = _prepare_sql(workdir)
            source_path = Path(workdir) / "main.py"
        else:
            suffix = {"python": ".py", "javascript": ".js", "java": ".java", "cpp": ".cpp"}[language]
            source = payload.source
            source_path = Path(workdir) / ("Main.java" if language == "java" else f"main{suffix}")
        source_path.write_text(source, encoding="utf-8")
        os.chmod(source_path, 0o444); os.chown(source_path, run_uid, run_uid)
        command = _command(language, str(source_path), workdir, run_uid)
        if isinstance(command, dict):
            return {**command, "message": command.get("output", "")[:2000], "cases": [], "passed": 0, "total": len(payload.tests), "runtime_ms": command.get("runtime_ms", 0), "memory_mb": command.get("memory_mb")}
        cases=[]; total_runtime=0; peak_memory=0.0; memory_known=False
        for case in payload.tests:
            case_input = case.input
            if language == "sql":
                data=json.loads(case.input); data["query"]=payload.source; case_input=json.dumps(data, separators=(",",":"))
            result=_run(command,case_input,workdir,2.5,run_uid)
            total_runtime += result["runtime_ms"]
            if result["memory_mb"] is not None:
                peak_memory=max(peak_memory,result["memory_mb"]); memory_known=True
            actual=result["output"].strip()
            expected=case.expected_output.strip()
            passed=result["status"]=="ok" and actual==expected
            cases.append({"index":case.index,"hidden":case.hidden,"passed":passed,"runtime_ms":result["runtime_ms"],"actual_output":actual[:MAX_OUTPUT],"expected_output":expected,"error_type":None if result["status"]=="ok" else result["status"]})
        return {"status":"accepted" if all(case["passed"] for case in cases) else "wrong_answer","passed":sum(case["passed"] for case in cases),"total":len(cases),"runtime_ms":total_runtime,"memory_mb":peak_memory if memory_known else None,"cases":cases}
    finally:
        _clean_workdir(workdir)


@app.get("/health")
def health():
    return {"status": "ready"}


@app.on_event("startup")
def set_socket_permissions():
    socket_path = os.path.join(os.environ.get("SANDBOX_SOCKET_DIR", "/run/sandbox"), "runner.sock")
    os.chmod(socket_path, 0o660)


@app.post("/execute")
def execute(payload: RunRequest):
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Coding runner is busy; retry shortly.")
    try:
        return _execute(payload)
    finally:
        slots.release()


if __name__ == "__main__":
    import uvicorn
    socket_dir=os.environ.get("SANDBOX_SOCKET_DIR", "/run/sandbox")
    Path(socket_dir).mkdir(parents=True, exist_ok=True)
    socket_path=os.path.join(socket_dir,"runner.sock")
    Path(socket_path).unlink(missing_ok=True)
    uvicorn.run(app, uds=socket_path, access_log=False)
