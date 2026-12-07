// Abhi sab kuch mock hai. Backend ready hone par har cheez API se aayegi.

export const MOCK_USER_SKILLS = [
  "React", "JavaScript", "Python", "FastAPI", "SQL", "Git", "REST API", "HTML", "CSS", "MongoDB",
];

export const MOCK_ANALYSIS = {
  fileName: "Dinesh_Jangra_Resume.pdf",
  atsScore: 72,
  skills: MOCK_USER_SKILLS,
  strengths: [
    "Clear tech stack with in-demand skills (React, FastAPI, SQL).",
    "Real work experience listed with responsibilities.",
    "Projects show full stack ownership.",
  ],
  weaknesses: [
    "Project bullets have no measurable results (users, speed, impact).",
    "No live links for projects.",
    "Education section is missing CGPA and dates.",
  ],
  suggestions: [
    "Add numbers: 'Reduced API response time by 30%' instead of 'Optimized APIs'.",
    "Put live demo and GitHub links under each project.",
    "Keep the resume to one page and use a single consistent date format.",
    "Move Skills above Projects for faster ATS keyword scanning.",
  ],
};

export const MOCK_RESUMES = [
  { id: 1, name: "Dinesh_Jangra_Resume.pdf", date: "03 Dec 2026", score: 72 },
  { id: 2, name: "Resume_v1.pdf", date: "18 Nov 2026", score: 61 },
];

export const ROLES = [
  { id: "frontend", name: "Frontend Developer", required: ["React", "JavaScript", "HTML", "CSS", "Git"], optional: ["TypeScript", "Testing", "Next.js"] },
  { id: "backend", name: "Backend Developer", required: ["Python", "FastAPI", "SQL", "REST API", "Docker"], optional: ["AWS", "Redis", "CI/CD"] },
  { id: "fullstack", name: "Full Stack Developer", required: ["React", "Python", "FastAPI", "SQL", "Git", "Docker"], optional: ["AWS", "TypeScript", "Testing"] },
  { id: "devops", name: "DevOps Engineer", required: ["Docker", "AWS", "CI/CD", "Linux", "Git"], optional: ["Kubernetes", "Terraform"] },
];

export const RESOURCES = {
  Docker: { title: "Docker for Beginners (Official Docs)", type: "Docs", url: "https://docs.docker.com/get-started/" },
  AWS: { title: "AWS Cloud Practitioner Essentials", type: "Course", url: "https://aws.amazon.com/training/" },
  "CI/CD": { title: "GitHub Actions Documentation", type: "Docs", url: "https://docs.github.com/actions" },
  TypeScript: { title: "TypeScript Handbook", type: "Docs", url: "https://www.typescriptlang.org/docs/" },
  Testing: { title: "Testing Library Docs", type: "Docs", url: "https://testing-library.com/docs/" },
  Linux: { title: "Linux Journey", type: "Course", url: "https://linuxjourney.com/" },
  Redis: { title: "Redis University", type: "Course", url: "https://university.redis.io/" },
  Kubernetes: { title: "Kubernetes Basics", type: "Docs", url: "https://kubernetes.io/docs/tutorials/kubernetes-basics/" },
  Terraform: { title: "Terraform Tutorials", type: "Course", url: "https://developer.hashicorp.com/terraform/tutorials" },
  "Next.js": { title: "Next.js Learn", type: "Course", url: "https://nextjs.org/learn" },
};

export const QUESTIONS = {
  frontend: [
    "Explain the difference between state and props in React.",
    "How does the virtual DOM work, and why is it useful?",
    "What is the difference between useEffect and useMemo?",
    "How would you improve the performance of a slow React page?",
    "Explain CSS Flexbox versus Grid and when you would use each.",
  ],
  backend: [
    "What is the difference between PUT and PATCH in REST APIs?",
    "How does JWT authentication work?",
    "Explain database indexing and when it helps.",
    "What is the difference between SQL joins: INNER, LEFT, RIGHT?",
    "How would you design rate limiting for an API?",
  ],
  fullstack: [
    "Walk me through what happens when a user logs in on your app.",
    "How do you structure a FastAPI project for maintainability?",
    "How do you handle CORS and why does it exist?",
    "Explain how you would design the database for a resume analyzer.",
    "How would you deploy a React and FastAPI app to production?",
  ],
  devops: [
    "What is the difference between a Docker image and a container?",
    "Explain a basic CI/CD pipeline.",
    "How do you manage secrets in deployments?",
    "What is infrastructure as code?",
    "How would you monitor a production service?",
  ],
};

export const MOCK_ACTIVITY = [
  { icon: "bi-file-earmark-check", text: "Resume analyzed: Dinesh_Jangra_Resume.pdf", time: "Today" },
  { icon: "bi-bullseye", text: "Role fit checked: Full Stack Developer (68%)", time: "Yesterday" },
  { icon: "bi-mic", text: "Mock interview completed: Backend Developer (7.2/10)", time: "3 days ago" },
];