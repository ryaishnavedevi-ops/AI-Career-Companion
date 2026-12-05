
# ---------------------------------------------------------
# Curated technical interview question bank
# ---------------------------------------------------------

TECHNICAL_QUESTION_BANK = {
    "python": {
        "beginner": [
            "What is the difference between a Python list and a tuple?",
            "How do dictionaries work in Python?",
        ],
        "intermediate": [
            "How do generators differ from regular functions in Python?",
            "How would you handle exceptions in a Python application?",
            "What is the difference between shallow and deep copying?",
        ],
        "advanced": [
            "How does the Global Interpreter Lock affect threaded Python programs?",
            "How would you investigate memory and performance problems in Python?",
        ],
        "concepts": [
            "Data types and collections",
            "Functions and scope",
            "Exception handling",
            "Iterators and generators",
            "Object-oriented programming",
        ],
    },

    "software development": {
        "beginner": ["How would you test a small application before releasing it?", "Why is version control useful in a team project?"],
        "intermediate": ["How would you investigate a bug that appears only after deployment?", "How would you design and test a small API feature?", "How would you review a change before merging it?"],
        "advanced": ["How would you plan a safe rollout of a breaking API change?", "How would you diagnose a regression across multiple services?"],
        "concepts": ["Testing and debugging", "Version control", "API contracts", "Deployment and rollback"],
    },
    "java": {
        "beginner": [
            "What are the main principles of object-oriented programming in Java?",
            "What is the difference between a class and an object?",
        ],
        "intermediate": [
            "When would you use an interface instead of an abstract class?",
            "How do ArrayList and HashMap differ in their use cases?",
        ],
        "advanced": [
            "How would you make a shared Java object thread-safe?",
            "How would you investigate excessive garbage collection in a Java application?",
        ],
        "concepts": [
            "Classes and objects",
            "Inheritance and polymorphism",
            "Collections framework",
            "Exception handling",
            "Concurrency",
        ],
    },

    "javascript": {
        "beginner": [
            "What is the difference between let, const and var?",
            "How do JavaScript arrays and objects differ?",
        ],
        "intermediate": [
            "How do promises and async/await handle asynchronous operations?",
            "What is a closure and when is it useful?",
        ],
        "advanced": [
            "How does the JavaScript event loop schedule microtasks and tasks?",
            "How would you identify and resolve a memory leak in a web application?",
        ],
        "concepts": [
            "Variables and scope",
            "Functions and closures",
            "Promises and async/await",
            "DOM manipulation",
            "Event loop",
        ],
    },

    "c++": {
        "beginner": [
            "What is the difference between a pointer and a reference?",
            "How do classes and objects work in C++?",
        ],
        "intermediate": [
            "How does RAII help manage resources in C++?",
            "When would you use a vector instead of a linked list?",
        ],
        "advanced": [
            "How do move semantics reduce unnecessary copying?",
            "How would you design a class that safely manages ownership of a resource?",
        ],
        "concepts": [
            "Pointers and references",
            "Object-oriented programming",
            "Standard Template Library",
            "Resource management",
            "Move semantics",
        ],
    },

    "sql": {
        "beginner": [
            "What is the difference between a primary key and a foreign key?",
            "How do WHERE and HAVING differ in SQL?",
        ],
        "intermediate": [
            "How do INNER JOIN and LEFT JOIN differ?",
            "How would you find duplicate records in a database table?",
        ],
        "advanced": [
            "How would you investigate and optimize a slow SQL query?",
            "How do transaction isolation levels affect concurrent database operations?",
        ],
        "concepts": [
            "SELECT and filtering",
            "Joins",
            "Aggregation",
            "Indexes",
            "Transactions",
        ],
    },

    "git": {
        "beginner": [
            "What is the difference between git add and git commit?",
            "Why are branches useful in Git?",
        ],
        "intermediate": [
            "How would you resolve a Git merge conflict?",
            "What is the difference between merging and rebasing?",
        ],
        "advanced": [
            "How would you safely revert a faulty commit on a shared branch?",
            "How would you investigate a regression using git bisect?",
        ],
        "concepts": [
            "Commits and staging",
            "Branches",
            "Merge conflicts",
            "Rebase and revert",
            "Collaborative workflows",
        ],
    },

    "docker": {
        "beginner": [
            "What is the difference between a Docker image and a container?",
            "Why are containers useful in software development?",
        ],
        "intermediate": [
            "How would you containerize a Python web application using Docker?",
            "What is the difference between Docker volumes and bind mounts?",
        ],
        "advanced": [
            "How would you reduce the size and security risks of a Docker image?",
            "How would you diagnose networking problems between Docker containers?",
        ],
        "concepts": [
            "Images and containers",
            "Dockerfiles",
            "Port mapping",
            "Volumes",
            "Container networking",
        ],
    },

    "react": {
        "beginner": [
            "What is the difference between props and state in React?",
            "What is a React component?",
        ],
        "intermediate": [
            "How does useEffect work and why are its dependencies important?",
            "When would you lift state to a parent component?",
        ],
        "advanced": [
            "How would you diagnose unnecessary re-rendering in a React application?",
            "How would you prevent race conditions when fetching data in React?",
        ],
        "concepts": [
            "Components and JSX",
            "Props and state",
            "React hooks",
            "Effect cleanup",
            "Rendering performance",
        ],
    },

    "html": {
        "beginner": [
            "What is semantic HTML and why is it useful?",
            "What is the purpose of HTML forms?",
        ],
        "intermediate": [
            "How would you make an HTML form accessible?",
            "How do semantic elements improve document structure?",
        ],
        "advanced": [
            "How would you audit a complex web page for accessibility problems?",
            "How would you structure a reusable and accessible navigation interface?",
        ],
        "concepts": [
            "Semantic elements",
            "Forms and labels",
            "Document structure",
            "Accessibility",
        ],
    },

    "css": {
        "beginner": [
            "How does the CSS box model work?",
            "What is the difference between margin and padding?",
        ],
        "intermediate": [
            "When would you use Flexbox instead of CSS Grid?",
            "How do specificity and the cascade determine applied styles?",
        ],
        "advanced": [
            "How would you design a maintainable responsive layout for a large application?",
            "How would you investigate unexpected layout shifts in a web page?",
        ],
        "concepts": [
            "Box model",
            "Cascade and specificity",
            "Flexbox and Grid",
            "Responsive design",
        ],
    },

    "machine learning": {
        "beginner": [
            "What is the difference between supervised and unsupervised learning?",
            "What is overfitting in machine learning?",
        ],
        "intermediate": [
            "How would you choose evaluation metrics for an imbalanced classification problem?",
            "How does cross-validation help assess model performance?",
        ],
        "advanced": [
            "How would you identify and prevent data leakage in a machine learning pipeline?",
            "How would you investigate model performance degradation after deployment?",
        ],
        "concepts": [
            "Supervised and unsupervised learning",
            "Data preprocessing",
            "Overfitting and regularization",
            "Evaluation metrics",
            "Cross-validation",
            "Data leakage",
        ],
    },

    "data structures": {
        "beginner": [
            "How do arrays and linked lists differ?",
            "What is the difference between a stack and a queue?",
        ],
        "intermediate": [
            "How would you choose a data structure for fast lookups?",
            "How do time and space complexity influence algorithm selection?",
        ],
        "advanced": [
            "How would you design an LRU cache with efficient lookup and eviction?",
            "How would you select data structures for a large graph traversal problem?",
        ],
        "concepts": [
            "Arrays and linked lists",
            "Stacks and queues",
            "Hash tables",
            "Trees and graphs",
            "Complexity analysis",
        ],
    },

    "rest api": {
        "beginner": [
            "What is a REST API?",
            "What are the common HTTP request methods?",
        ],
        "intermediate": [
            "How would you design an API endpoint with input validation and error handling?",
            "What is the difference between authentication and authorization?",
        ],
        "advanced": [
            "How would you design an API operation that remains safe when clients retry requests?",
            "How would you diagnose performance bottlenecks in an API service?",
        ],
        "concepts": [
            "HTTP methods",
            "Status codes",
            "Request validation",
            "Authentication and authorization",
            "Idempotency",
        ],
    },

    "flask": {
        "beginner": [
            "How do routes work in Flask?",
            "How does Flask receive and return HTTP data?",
        ],
        "intermediate": [
            "How would you organize a Flask application using blueprints?",
            "How would you validate incoming request data in Flask?",
        ],
        "advanced": [
            "How would you test a Flask application that depends on a database?",
            "How would you diagnose performance and reliability problems in a deployed Flask application?",
        ],
        "concepts": [
            "Routing",
            "Request and response handling",
            "Blueprints",
            "Error handling",
            "Testing",
        ],
    },
}


# ---------------------------------------------------------
# Skill aliases
# ---------------------------------------------------------

SKILL_ALIASES = {
    "js": "javascript",
    "react.js": "react",
    "reactjs": "react",
    "html5": "html",
    "css3": "css",
    "ml": "machine learning",
    "rest": "rest api",
    "restful api": "rest api",
    "rest apis": "rest api",
    "data structures and algorithms": "data structures",
    "dsa": "data structures",
}


SOFT_SKILLS = {
    "communication",
    "communication skills",
    "written communication",
    "verbal communication",
    "teamwork",
    "collaboration",
    "leadership",
    "problem-solving",
    "problem solving",
    "critical thinking",
    "adaptability",
    "time management",
    "creativity",
    "attention to detail",
    "interpersonal skills",
}


# ---------------------------------------------------------
# Generic fallback templates
# ---------------------------------------------------------

GENERIC_TECHNICAL_QUESTIONS = {
    "beginner": [
        "What is {topic}, and why is it useful?",
        "What are the fundamental concepts of {topic}?",
        "Can you describe a simple use case for {topic}?",
    ],
    "intermediate": [
        "How would you apply {topic} to a practical problem relevant to this role?",
        "What common mistakes should you avoid when working with {topic}?",
        "How would you test whether a solution involving {topic} works correctly?",
    ],
    "advanced": [
        "What trade-offs would you consider when selecting an approach involving {topic}?",
        "How would you diagnose a complex problem involving {topic}?",
        "How would you evaluate the reliability and limitations of a solution involving {topic}?",
    ],
}


# ---------------------------------------------------------
# Behavioral questions
# ---------------------------------------------------------

BEHAVIORAL_QUESTIONS = [
    "Tell me about yourself and your career interests.",
    "Why are you interested in this internship?",
    "Describe a time when you had to learn something unfamiliar.",
    "How do you respond to constructive feedback?",
    "How would you handle competing deadlines?",
    "Describe a challenge you faced and how you approached it.",
    "How would you handle a disagreement within a team?",
    "What skills would you like to develop during this internship?",
    "How do you approach a task when the requirements are unclear?",
    "What questions would you ask your interviewer about this role?",
]


# ---------------------------------------------------------
# Question bank access
# ---------------------------------------------------------

def normalize_topic(topic):
    """Normalize a topic for question bank lookup."""

    key = " ".join(topic.strip().casefold().split())

    return SKILL_ALIASES.get(key, key)


def is_soft_skill(topic):
    """Identify recognized behavioral preparation topics."""

    return normalize_topic(topic) in SOFT_SKILLS


def get_technical_questions(
    topic,
    difficulty="intermediate",
):
    """Return curated questions or topic-based fallbacks."""

    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("A valid topic is required.")

    if difficulty not in GENERIC_TECHNICAL_QUESTIONS:
        raise ValueError("Unsupported interview difficulty.")

    key = normalize_topic(topic)

    entry = TECHNICAL_QUESTION_BANK.get(key)

    if entry:
        return list(entry[difficulty])

    return [
        template.format(topic=topic.strip())
        for template in GENERIC_TECHNICAL_QUESTIONS[difficulty]
    ]


def get_revision_concepts(topic):
    """Return concepts to revise for a preparation topic."""

    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("A valid topic is required.")

    key = normalize_topic(topic)

    entry = TECHNICAL_QUESTION_BANK.get(key)

    if entry:
        return list(entry["concepts"])

    if is_soft_skill(topic):
        return [
            f"Practical examples of {topic}",
            "Situation, task, action and result",
            "Lessons learned and improvement",
        ]

    return [
        f"Fundamental concepts of {topic}",
        f"Practical applications of {topic}",
        f"Common mistakes and limitations of {topic}",
        f"Testing and evaluating solutions involving {topic}",
    ]
