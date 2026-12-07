"""Small, deterministic starter bank used in mock mode and local development."""
from sqlalchemy.orm import Session, selectinload

from app.models.coding import CodingProblem, CodingProblemLanguage, CodingTestCase

LANGS = "python,javascript,java,cpp"

PROBLEMS = [
    {
        "slug": "reverse-string", "title": "Reverse a String", "topic": "strings", "difficulty": "easy",
        "statement": "Read one line of text and print its characters in reverse order. Preserve spaces and punctuation.",
        "constraints_text": "Input contains one UTF-8 line with at most 100000 characters.",
        "hints_text": "The input is a line, not a list of words.\nMost languages can reverse an indexed sequence in linear time.\nBuild the reversed line once; avoid repeated concatenation for large inputs.",
        "solution_text": "Read the full line, reverse the character sequence, and write one line. The expected time is O(n) and auxiliary space is O(n).",
        "complexity_time": "O(n)", "complexity_space": "O(n)", "review_keywords": "reverse,sequence,line",
        "tests": [("hello\n", "olleh"), ("a b!\n", "!b a"), ("\n", "")],
    },
    {
        "slug": "two-sum", "title": "Two Sum", "topic": "hashing", "difficulty": "easy",
        "statement": "Input: n, then n integers, then target. Print the two distinct zero-based indices whose values sum to target. Exactly one pair exists.",
        "constraints_text": "2 <= n <= 100000. Values fit signed 32-bit integers.",
        "hints_text": "A quadratic pair scan is a useful starting point.\nRemember previously seen values and their indices.\nFor each value, check whether target minus that value was already seen.",
        "solution_text": "Scan once with a hash map from value to index. For each value, check its complement before inserting it. Expected time O(n), space O(n).",
        "complexity_time": "O(n) expected", "complexity_space": "O(n)", "review_keywords": "complement,hash,map,index",
        "tests": [("4\n2 7 11 15\n9\n", "0 1"), ("3\n3 2 4\n6\n", "1 2"), ("2\n-1 5\n4\n", "0 1")],
    },
    {
        "slug": "maximum-subarray", "title": "Maximum Subarray Sum", "topic": "arrays", "difficulty": "medium",
        "statement": "Input: n followed by n integers. Print the maximum sum of any non-empty contiguous subarray.",
        "constraints_text": "1 <= n <= 200000. Values fit signed 32-bit integers.",
        "hints_text": "The subarray must be contiguous and non-empty.\nAt each position, compare starting fresh with extending the previous best ending here.\nTrack both the best sum ending at the current item and the best seen overall.",
        "solution_text": "Use Kadane's recurrence: ending = max(value, ending + value), best = max(best, ending). Time O(n), space O(1).",
        "complexity_time": "O(n)", "complexity_space": "O(1)", "review_keywords": "kadane,contiguous,maximum,sum",
        "tests": [("9\n-2 1 -3 4 -1 2 1 -5 4\n", "6"), ("1\n5\n", "5"), ("4\n-8 -3 -6 -2\n", "-2")],
    },
    {
        "slug": "binary-tree-depth", "title": "Maximum Binary Tree Depth", "topic": "trees", "difficulty": "medium",
        "statement": "Input is a JSON array of level-order node values, using null for missing nodes (for example [3,9,20,null,null,15,7]). Print the tree's maximum depth. An empty array has depth 0.",
        "constraints_text": "At most 10000 entries. Values are integers or null.",
        "hints_text": "A queue can visit nodes level by level.\nOnly non-null nodes contribute to depth.\nAlternatively, define depth(node) as one plus the larger child depth, with null depth zero.",
        "solution_text": "Build child links from level order and use breadth-first search, counting levels. Time O(n), space O(n).",
        "complexity_time": "O(n)", "complexity_space": "O(n)", "review_keywords": "tree,depth,queue,bfs,recursion",
        "tests": [("[3,9,20,null,null,15,7]\n", "3"), ("[]\n", "0"), ("[1,2]\n", "2")],
    },
    {
        "slug": "graph-reachability", "title": "Graph Reachability", "topic": "graphs", "difficulty": "easy",
        "statement": "Input: n m, then m undirected edges as zero-based vertex pairs, then source and destination. Print YES if destination is reachable from source, otherwise NO.",
        "constraints_text": "1 <= n <= 100000. The graph may be disconnected and may contain cycles.",
        "hints_text": "Represent each edge in both directions.\nStart a traversal at the source and remember visited vertices.\nStop once the destination is visited; the traversal is O(n + m).",
        "solution_text": "Use BFS or DFS with an adjacency list and visited set. Time O(n + m), space O(n + m).",
        "complexity_time": "O(n + m)", "complexity_space": "O(n + m)", "review_keywords": "bfs,dfs,visited,adjacency,graph",
        "tests": [("5 4\n0 1\n1 2\n3 4\n2 3\n0 4\n", "YES"), ("4 1\n0 1\n0 3\n", "NO"), ("1 0\n0 0\n", "YES")],
    },
    {
        "slug": "fibonacci-dp", "title": "Fibonacci with Dynamic Programming", "topic": "dynamic-programming", "difficulty": "easy",
        "statement": "Read n and print the zero-based Fibonacci number F(n), where F(0)=0 and F(1)=1.",
        "constraints_text": "0 <= n <= 90.",
        "hints_text": "The first two values are given.\nEach later value depends on the previous two.\nYou only need to retain two values, so the extra space can be constant.",
        "solution_text": "Iteratively update the previous two Fibonacci values. Time O(n), space O(1).",
        "complexity_time": "O(n)", "complexity_space": "O(1)", "review_keywords": "dynamic,previous,iterative,dp",
        "tests": [("0\n", "0"), ("10\n", "55"), ("50\n", "12586269025")],
    },
    {
        "slug": "debug-range-sum", "title": "Debug: Inclusive Range Sum", "topic": "debugging", "difficulty": "easy",
        "statement": "Read integers start and end (start <= end). Print the inclusive sum start + ... + end. Be careful with the upper bound.",
        "constraints_text": "-1000000 <= start <= end <= 1000000.",
        "hints_text": "Check whether your loop includes end.\nThe arithmetic-series formula also works for negative endpoints.\nCount is end - start + 1; multiply by the average of the endpoints.",
        "solution_text": "Use count * (start + end) / 2 with exact integer arithmetic, or an inclusive loop. O(1) formula time; O(1) space.",
        "complexity_time": "O(1)", "complexity_space": "O(1)", "review_keywords": "inclusive,boundary,end,start",
        "tests": [("1 5\n", "15"), ("-2 2\n", "0"), ("7 7\n", "7")],
    },
    {
        "slug": "sql-department-count", "title": "SQL: Count Employees by Department", "topic": "SQL", "difficulty": "easy", "kind": "sql", "supported_languages": "sql",
        "statement": "Write one SELECT query that returns department and employee_count for every department, including departments with zero employees. Order by department name ascending. Tables: departments(id, name), employees(id, department_id).",
        "constraints_text": "Use a single read-only SELECT statement. Return columns department and employee_count.",
        "hints_text": "Departments with no employees must still appear.\nChoose the join type that preserves every department.\nGroup by department id and name; count a non-null employee key.",
        "solution_text": "SELECT d.name AS department, COUNT(e.id) AS employee_count FROM departments d LEFT JOIN employees e ON e.department_id = d.id GROUP BY d.id, d.name ORDER BY d.name;",
        "complexity_time": "Depends on database indexes", "complexity_space": "Depends on query plan", "review_keywords": "left join,count,group by,order by",
        "tests": [("{\"tables\":{\"departments\":[[\"id\",\"INTEGER\"],[\"name\",\"TEXT\"]],\"employees\":[[\"id\",\"INTEGER\"],[\"department_id\",\"INTEGER\"]]},\"rows\":{\"departments\":[[1,\"Engineering\"],[2,\"Sales\"],[3,\"Support\"]],\"employees\":[[1,1],[2,1],[3,2]]}}", "[[\"Engineering\",2],[\"Sales\",1],[\"Support\",0]]")],
    },
    {
        "slug": "system-design-rate-limiter", "title": "System Design: API Rate Limiter", "topic": "system-design", "difficulty": "medium", "kind": "written", "supported_languages": "system_design",
        "statement": "Describe a rate limiter for a multi-instance public API. Cover the algorithm, shared state, failure behavior, and how you would test it.",
        "constraints_text": "Answer in 3-10 concise sentences. Do not include confidential infrastructure details.",
        "hints_text": "State the limit key and time window.\nExplain how instances share counters and handle atomic updates.\nDiscuss store outages, bursts, and tests at boundaries and under concurrency.",
        "solution_text": "A token bucket per authenticated client can allow controlled bursts and refill at a configured rate. Store bucket state in a shared low-latency service and update atomically. Define fail-open or fail-closed behavior for store outages based on endpoint risk, emit aggregate metrics, and test boundaries, concurrency, clock behavior, and outages.",
        "complexity_time": "N/A (design response)", "complexity_space": "N/A (design response)", "review_keywords": "bucket,shared,atomic,fail,concurrency,metrics,test",
        "tests": [],
    },
]


def ensure_seeded(db: Session) -> None:
    for item in PROBLEMS:
        problem = db.query(CodingProblem).filter_by(slug=item["slug"]).first()
        values = {key: value for key, value in item.items() if key != "tests"}
        languages = values.pop("supported_languages", LANGS).split(",")
        if not problem:
            problem = CodingProblem(**values)
            db.add(problem); db.flush()
        existing_languages = {row.language for row in problem.languages}
        problem.languages.extend(CodingProblemLanguage(language=language) for language in languages if language not in existing_languages)
        if not problem.tests:
            problem.tests = [CodingTestCase(ordinal=index, input_data=case[0], expected_output=case[1], hidden=index > max(1, len(item["tests"]) - 1)) for index, case in enumerate(item["tests"], start=1)]
    db.commit()


def list_problems(db: Session):
    ensure_seeded(db)
    return db.query(CodingProblem).options(selectinload(CodingProblem.tests), selectinload(CodingProblem.languages)).filter_by(active=True).order_by(CodingProblem.topic, CodingProblem.title).all()
