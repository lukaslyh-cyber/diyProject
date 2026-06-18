from __future__ import annotations


TOPIC_TREE: dict[str, dict[str, list[str]]] = {
    "AI Coding": {
        "Code Generation": ["code generation", "generate code", "coding", "copilot"],
        "Repo-level Coding": ["repo-level", "repository", "codebase", "context"],
        "Coding Agent": ["coding agent", "issue", "pull request", "pr", "bug fixing"],
    },
    "Agentic Software Engineering": {
        "Task-level Coding Agent": ["task-level", "software agent", "coding task"],
        "Multi-agent Development": ["multi-agent", "agent collaboration", "sub-agent"],
        "Agent Workflow": ["agent workflow", "tool use", "autonomous workflow"],
    },
    "AI Testing": {
        "Unit Test Generation": ["unit test", "test generation", "generate tests"],
        "E2E Test Generation": ["e2e", "end-to-end test"],
        "Regression Testing": ["regression", "test suite"],
        "Agentic Verification": ["verification", "agentic verification", "validate"],
    },
    "AI Code Review": {
        "PR Review": ["pr review", "pull request review", "code review"],
        "Static Analysis": ["static analysis", "lint", "scanner"],
        "Security Review": ["security review", "vulnerability", "sast"],
    },
    "AI DevOps": {
        "CI Failure Analysis": ["ci failure", "ci/cd", "pipeline failure", "build failure"],
        "Build Fixing": ["build fix", "fix build", "build fixing"],
        "Deployment Risk Analysis": ["deployment risk", "release risk"],
    },
    "AI Requirement Engineering": {
        "Requirement Parsing": ["requirement parsing", "requirements"],
        "Requirement-to-Code": ["requirement-to-code", "requirement to code"],
        "Requirement-to-Test": ["requirement-to-test", "requirement to test"],
    },
    "AI IDE / Developer Tools": {
        "IDE Agent": ["ide agent", "ide", "editor agent"],
        "Tool Use": ["tool use", "function calling", "tools"],
        "MCP": ["mcp", "model context protocol"],
        "Repo Context Management": ["repo context", "context management", "long context"],
    },
    "Evaluation / Benchmark": {
        "SWE-bench": ["swe-bench", "swe bench"],
        "HumanEval": ["humaneval", "human eval"],
        "Coding Agent Evaluation": ["agent evaluation", "coding benchmark"],
        "Testing Benchmark": ["testing benchmark"],
    },
}


CORE_TOPIC_WEIGHTS = {
    "AI Coding": 1.2,
    "Coding Agent": 1.3,
    "Agentic Software Engineering": 1.3,
    "AI Testing": 1.25,
    "AI Code Review": 1.2,
    "AI DevOps": 1.15,
    "CI/CD Automation": 1.1,
    "AI Requirement Engineering": 1.15,
    "AI IDE": 1.2,
    "Developer Tools": 1.0,
    "Software Engineering Benchmark": 1.0,
    "MCP": 0.9,
    "General AI Model": 0.5,
    "Funding News": 0.2,
}
