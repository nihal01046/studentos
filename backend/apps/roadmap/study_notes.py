"""
GO StudentOS Curated Career Roadmap Study Notes Reference
Zero ORM imports. Pure deterministic curriculum reference.
Skills are studied via structured written study notes, key code notes, practice
projects, and interview Q&As rather than external video links.
"""

from copy import deepcopy
from typing import Dict, List, Optional

STUDY_NOTE_CATEGORIES: List[str] = [
    "Languages",
    "Frameworks",
    "Databases",
    "Tools",
    "Concepts",
    "Soft Skills",
]

STUDY_NOTES_DATA: List[dict] = [
    {
        "slug": "python",
        "name": "Python",
        "category": "Languages",
        "overview": "High-level, dynamically typed language used for web, data, AI and automation.",
        "roadmap": {
            "beginner": [
                "Variables and types",
                "Conditions and loops",
                "Functions",
                "Lists, dicts, sets, tuples"
            ],
            "intermediate": [
                "Classes",
                "Modules and pip",
                "Exceptions",
                "File handling",
                "Comprehensions"
            ],
            "advanced": [
                "Decorators",
                "Generators",
                "asyncio",
                "Type hints",
                "pytest"
            ]
        },
        "key_notes": [
            "Indentation defines blocks. Example: `squares = [x*x for x in range(5)]`",
            "Lists are mutable, tuples are immutable; dict lookup is O(1) on average.",
            "Avoid mutable default arguments; use `None` and create the object inside."
        ],
        "practice_project": "Command-line expense tracker that saves to a file.",
        "interview_questions": [
            {
                "question": "List vs tuple?",
                "answer": "A list can change; a tuple cannot."
            },
            {
                "question": "What is a decorator?",
                "answer": "A function that wraps another to add behaviour."
            }
        ]
    },
    {
        "slug": "javascript",
        "name": "JavaScript",
        "category": "Languages",
        "overview": "The scripting language of the browser, also used on servers.",
        "roadmap": {
            "beginner": [
                "let and const",
                "Types",
                "Functions",
                "Arrays and objects"
            ],
            "intermediate": [
                "DOM and events",
                "Closures",
                "ES modules",
                "Array methods",
                "JSON"
            ],
            "advanced": [
                "Event loop",
                "Promises and async/await",
                "Prototypes",
                "Performance"
            ]
        },
        "key_notes": [
            "Prefer `===`, which compares without type coercion.",
            "A closure is a function that remembers variables from its outer scope.",
            "Example: `const data = await fetch(url).then(r => r.json())`"
        ],
        "practice_project": "To-do app with filtering and saved state.",
        "interview_questions": [
            {
                "question": "var vs let?",
                "answer": "var is function-scoped; let is block-scoped."
            },
            {
                "question": "What does the event loop do?",
                "answer": "Runs queued callbacks when the call stack is empty."
            }
        ]
    },
    {
        "slug": "typescript",
        "name": "TypeScript",
        "category": "Languages",
        "overview": "JavaScript with static types, compiled to plain JavaScript.",
        "roadmap": {
            "beginner": [
                "Basic types",
                "Interfaces",
                "Type aliases",
                "Function typing"
            ],
            "intermediate": [
                "Unions",
                "Narrowing",
                "Generics",
                "tsconfig"
            ],
            "advanced": [
                "Utility types",
                "Mapped and conditional types",
                "Declaration files"
            ]
        },
        "key_notes": [
            "Types are erased at runtime, so validate external data yourself.",
            "Prefer `unknown` to `any`; it forces a check before use.",
            "Example: `function first<T>(a: T[]): T | undefined { return a[0] }`"
        ],
        "practice_project": "Convert a JavaScript to-do app to strict TypeScript.",
        "interview_questions": [
            {
                "question": "interface vs type?",
                "answer": "Both describe shapes; only type can name unions, only interface can be reopened."
            },
            {
                "question": "What are generics?",
                "answer": "Type parameters that keep code reusable and type-safe."
            }
        ]
    },
    {
        "slug": "java",
        "name": "Java",
        "category": "Languages",
        "overview": "Statically typed, object-oriented language running on the JVM.",
        "roadmap": {
            "beginner": [
                "Syntax",
                "Primitive types",
                "Loops",
                "Methods",
                "Arrays"
            ],
            "intermediate": [
                "OOP",
                "Collections",
                "Exceptions",
                "Generics",
                "File I/O"
            ],
            "advanced": [
                "Streams and lambdas",
                "Concurrency",
                "JVM memory and garbage collection"
            ]
        },
        "key_notes": [
            "Source compiles to bytecode, which the JVM runs on any platform.",
            "Compare object contents with `equals()`; `==` compares references.",
            "Override `hashCode()` whenever you override `equals()`."
        ],
        "practice_project": "Library management system using collections.",
        "interview_questions": [
            {
                "question": "JDK vs JRE vs JVM?",
                "answer": "JDK has development tools, JRE runs programs, JVM executes bytecode."
            },
            {
                "question": "Abstract class vs interface?",
                "answer": "A class extends one abstract class but can implement many interfaces."
            }
        ]
    },
    {
        "slug": "cpp",
        "name": "C++",
        "category": "Languages",
        "overview": "Compiled, high-performance language with OOP and generic programming.",
        "roadmap": {
            "beginner": [
                "I/O",
                "Types",
                "Control flow",
                "Functions",
                "References"
            ],
            "intermediate": [
                "Classes",
                "STL containers and algorithms",
                "Templates",
                "Operator overloading"
            ],
            "advanced": [
                "RAII",
                "Smart pointers",
                "Move semantics",
                "Multithreading"
            ]
        },
        "key_notes": [
            "RAII ties a resource to an object's lifetime, so it is released automatically.",
            "Prefer `std::vector` and `std::unique_ptr` to raw arrays and `new`.",
            "A base class used polymorphically needs a virtual destructor."
        ],
        "practice_project": "Bank account system using STL.",
        "interview_questions": [
            {
                "question": "Pointer vs reference?",
                "answer": "A pointer can be null and reseated; a reference cannot be reseated."
            },
            {
                "question": "What is a virtual function?",
                "answer": "One resolved at runtime by the object's actual type."
            }
        ]
    },
    {
        "slug": "c",
        "name": "C",
        "category": "Languages",
        "overview": "Low-level procedural language behind operating systems and embedded software.",
        "roadmap": {
            "beginner": [
                "Types",
                "Operators",
                "Loops",
                "Functions",
                "Arrays"
            ],
            "intermediate": [
                "Pointers",
                "Strings",
                "Structs",
                "File I/O"
            ],
            "advanced": [
                "Dynamic memory",
                "Function pointers",
                "Preprocessor",
                "Debugging memory errors"
            ]
        },
        "key_notes": [
            "Every `malloc` needs a matching `free`, and check for NULL.",
            "Strings are char arrays ending in `'\\0'`.",
            "Out-of-bounds access is undefined behaviour."
        ],
        "practice_project": "Student record system with file storage.",
        "interview_questions": [
            {
                "question": "malloc vs calloc?",
                "answer": "calloc zero-initialises the memory; malloc does not."
            },
            {
                "question": "What is a dangling pointer?",
                "answer": "A pointer to memory that is no longer valid."
            }
        ]
    },
    {
        "slug": "csharp",
        "name": "C#",
        "category": "Languages",
        "overview": "Modern object-oriented language on .NET for web, desktop and games.",
        "roadmap": {
            "beginner": [
                "Types",
                "Control flow",
                "Methods",
                "Classes"
            ],
            "intermediate": [
                "Interfaces",
                "Collections",
                "LINQ",
                "Exceptions",
                "Properties"
            ],
            "advanced": [
                "async/await",
                "Dependency injection",
                "Delegates and events"
            ]
        },
        "key_notes": [
            "Value types (struct) are copied; reference types (class) share the object.",
            "LINQ example: `list.Where(x => x > 5).Select(x => x * 2)`",
            "Use `using` to dispose resources reliably."
        ],
        "practice_project": "Inventory manager console app.",
        "interview_questions": [
            {
                "question": "class vs struct?",
                "answer": "class is a reference type; struct is a value type."
            },
            {
                "question": "What is LINQ?",
                "answer": "A query syntax built into the language for collections and data."
            }
        ]
    },
    {
        "slug": "go",
        "name": "Go",
        "category": "Languages",
        "overview": "Simple compiled language built for concurrent services.",
        "roadmap": {
            "beginner": [
                "Packages",
                "Variables",
                "Loops",
                "Functions",
                "Slices and maps"
            ],
            "intermediate": [
                "Structs",
                "Interfaces",
                "Error handling",
                "Modules",
                "Testing"
            ],
            "advanced": [
                "Goroutines",
                "Channels",
                "context",
                "Profiling"
            ]
        },
        "key_notes": [
            "Errors are returned values: `if err != nil { return err }`",
            "`go f()` starts a goroutine; channels pass data between goroutines.",
            "Interfaces are satisfied implicitly."
        ],
        "practice_project": "Concurrent URL health checker.",
        "interview_questions": [
            {
                "question": "Array vs slice?",
                "answer": "An array has fixed size; a slice is a resizable view of one."
            },
            {
                "question": "What is defer?",
                "answer": "Runs a call when the surrounding function returns."
            }
        ]
    },
    {
        "slug": "rust",
        "name": "Rust",
        "category": "Languages",
        "overview": "Systems language giving memory safety without a garbage collector.",
        "roadmap": {
            "beginner": [
                "Variables and mutability",
                "Types",
                "Functions",
                "Control flow"
            ],
            "intermediate": [
                "Ownership",
                "Borrowing",
                "Structs and enums",
                "match",
                "Result and Option"
            ],
            "advanced": [
                "Lifetimes",
                "Traits",
                "Concurrency",
                "async"
            ]
        },
        "key_notes": [
            "Each value has one owner and is dropped when the owner leaves scope.",
            "You may have many shared borrows or one mutable borrow at a time.",
            "Use `?` to pass errors up to the caller."
        ],
        "practice_project": "CLI text search tool.",
        "interview_questions": [
            {
                "question": "What is ownership?",
                "answer": "Rules that manage memory at compile time."
            },
            {
                "question": "Option vs Result?",
                "answer": "Option means value or nothing; Result means success or error."
            }
        ]
    },
    {
        "slug": "kotlin",
        "name": "Kotlin",
        "category": "Languages",
        "overview": "Concise JVM language and the preferred language for Android.",
        "roadmap": {
            "beginner": [
                "val and var",
                "Functions",
                "Control flow",
                "Collections"
            ],
            "intermediate": [
                "Null safety",
                "Data classes",
                "Extension functions",
                "Lambdas"
            ],
            "advanced": [
                "Coroutines",
                "Flow",
                "Sealed classes"
            ]
        },
        "key_notes": [
            "`String?` can be null; `String` cannot.",
            "Safe call and default: `name?.length ?: 0`",
            "Data classes generate equals, hashCode, toString and copy."
        ],
        "practice_project": "Android notes app.",
        "interview_questions": [
            {
                "question": "val vs var?",
                "answer": "val cannot be reassigned; var can."
            },
            {
                "question": "What is a coroutine?",
                "answer": "A suspendable computation for asynchronous work."
            }
        ]
    },
    {
        "slug": "swift",
        "name": "Swift",
        "category": "Languages",
        "overview": "Apple's language for iOS, macOS and related platforms.",
        "roadmap": {
            "beginner": [
                "let and var",
                "Types",
                "Functions",
                "Collections"
            ],
            "intermediate": [
                "Optionals",
                "Structs and classes",
                "Protocols",
                "Closures"
            ],
            "advanced": [
                "async/await",
                "Automatic reference counting",
                "SwiftUI state"
            ]
        },
        "key_notes": [
            "Unwrap optionals safely with `if let` or `guard let`.",
            "Structs are value types; classes are reference types.",
            "Use `weak` references to break retain cycles."
        ],
        "practice_project": "Habit tracker with SwiftUI.",
        "interview_questions": [
            {
                "question": "What is an optional?",
                "answer": "A type that holds a value or nil."
            },
            {
                "question": "What is a protocol?",
                "answer": "A set of requirements that types adopt."
            }
        ]
    },
    {
        "slug": "php",
        "name": "PHP",
        "category": "Languages",
        "overview": "Server-side scripting language widely used for websites.",
        "roadmap": {
            "beginner": [
                "Syntax",
                "Variables",
                "Arrays",
                "Functions",
                "Forms"
            ],
            "intermediate": [
                "OOP",
                "Sessions",
                "PDO database access",
                "Composer"
            ],
            "advanced": [
                "Laravel",
                "Security",
                "Caching",
                "Testing"
            ]
        },
        "key_notes": [
            "Use prepared statements to prevent SQL injection.",
            "Store passwords with `password_hash()` and check with `password_verify()`.",
            "Escape output with `htmlspecialchars()`."
        ],
        "practice_project": "Blog with login and CRUD.",
        "interview_questions": [
            {
                "question": "GET vs POST?",
                "answer": "GET puts data in the URL; POST sends it in the body."
            },
            {
                "question": "What is Composer?",
                "answer": "PHP's dependency manager."
            }
        ]
    },
    {
        "slug": "ruby",
        "name": "Ruby",
        "category": "Languages",
        "overview": "Expressive object-oriented language, known for Ruby on Rails.",
        "roadmap": {
            "beginner": [
                "Syntax",
                "Arrays and hashes",
                "Methods",
                "Loops"
            ],
            "intermediate": [
                "Classes",
                "Modules and mixins",
                "Blocks",
                "Gems"
            ],
            "advanced": [
                "Metaprogramming",
                "Rails",
                "Testing with RSpec"
            ]
        },
        "key_notes": [
            "Everything is an object, including numbers.",
            "Blocks: `[1,2,3].map { |n| n * 2 }`",
            "Only `nil` and `false` are falsy."
        ],
        "practice_project": "Simple Rails bookstore.",
        "interview_questions": [
            {
                "question": "What is a mixin?",
                "answer": "A module included in a class to share methods."
            },
            {
                "question": "Symbol vs string?",
                "answer": "A symbol is an immutable, reused identifier."
            }
        ]
    },
    {
        "slug": "sql",
        "name": "SQL",
        "category": "Languages",
        "overview": "Language for querying and changing relational data.",
        "roadmap": {
            "beginner": [
                "SELECT",
                "WHERE",
                "ORDER BY",
                "INSERT, UPDATE, DELETE"
            ],
            "intermediate": [
                "Joins",
                "GROUP BY and HAVING",
                "Subqueries",
                "Constraints"
            ],
            "advanced": [
                "Indexes",
                "Window functions",
                "Transactions",
                "Query plans"
            ]
        },
        "key_notes": [
            "WHERE filters rows before grouping; HAVING filters groups.",
            "LEFT JOIN keeps every row of the left table.",
            "Never run UPDATE or DELETE without checking the WHERE clause."
        ],
        "practice_project": "Query a college database for results and attendance.",
        "interview_questions": [
            {
                "question": "INNER vs LEFT JOIN?",
                "answer": "INNER keeps matches only; LEFT keeps all left rows."
            },
            {
                "question": "What is a primary key?",
                "answer": "A unique, non-null identifier for a row."
            }
        ]
    },
    {
        "slug": "html",
        "name": "HTML",
        "category": "Languages",
        "overview": "Markup language that gives web pages their structure.",
        "roadmap": {
            "beginner": [
                "Document structure",
                "Headings",
                "Links",
                "Images",
                "Lists"
            ],
            "intermediate": [
                "Forms",
                "Tables",
                "Semantic elements",
                "Media"
            ],
            "advanced": [
                "Accessibility",
                "SEO metadata",
                "Responsive images"
            ]
        },
        "key_notes": [
            "Use semantic tags such as header, nav, main and footer.",
            "Give images meaningful `alt` text.",
            "Connect each input to a `label`."
        ],
        "practice_project": "Personal portfolio page.",
        "interview_questions": [
            {
                "question": "Block vs inline?",
                "answer": "Block starts a new line; inline flows within text."
            },
            {
                "question": "Why semantic HTML?",
                "answer": "Better accessibility, SEO and readability."
            }
        ]
    },
    {
        "slug": "css",
        "name": "CSS",
        "category": "Languages",
        "overview": "Style language controlling layout and appearance.",
        "roadmap": {
            "beginner": [
                "Selectors",
                "Colours and fonts",
                "Box model"
            ],
            "intermediate": [
                "Flexbox",
                "Grid",
                "Positioning",
                "Media queries"
            ],
            "advanced": [
                "Variables",
                "Animations",
                "Specificity control",
                "Container queries"
            ]
        },
        "key_notes": [
            "Box model: content, padding, border, margin.",
            "Flexbox is for one dimension; Grid is for two.",
            "Specificity order: id beats class, class beats element."
        ],
        "practice_project": "Responsive landing page.",
        "interview_questions": [
            {
                "question": "relative vs absolute?",
                "answer": "relative offsets from its own place; absolute from a positioned ancestor."
            },
            {
                "question": "What is box-sizing border-box?",
                "answer": "Width includes padding and border."
            }
        ]
    },
    {
        "slug": "django",
        "name": "Django",
        "category": "Frameworks",
        "overview": "Batteries-included Python web framework.",
        "roadmap": {
            "beginner": [
                "Project and apps",
                "URLs",
                "Views",
                "Templates",
                "Models"
            ],
            "intermediate": [
                "ORM",
                "Forms",
                "Admin",
                "Authentication",
                "Migrations"
            ],
            "advanced": [
                "Django REST Framework",
                "Caching",
                "Query optimisation",
                "Deployment"
            ]
        },
        "key_notes": [
            "Follows Model-View-Template.",
            "Run `makemigrations` then `migrate` after model changes.",
            "Use `select_related` and `prefetch_related` to avoid N+1 queries."
        ],
        "practice_project": "Student portal with login and CRUD.",
        "interview_questions": [
            {
                "question": "What is the ORM?",
                "answer": "A layer that maps Python classes to database tables."
            },
            {
                "question": "What is middleware?",
                "answer": "Code that processes every request and response."
            }
        ]
    },
    {
        "slug": "fastapi",
        "name": "FastAPI",
        "category": "Frameworks",
        "overview": "Python API framework based on type hints.",
        "roadmap": {
            "beginner": [
                "Routes",
                "Path and query parameters",
                "Request bodies"
            ],
            "intermediate": [
                "Pydantic models",
                "Dependencies",
                "Error handling",
                "Database access"
            ],
            "advanced": [
                "async endpoints",
                "Authentication",
                "Background tasks",
                "Testing"
            ]
        },
        "key_notes": [
            "Interactive docs are generated at `/docs`.",
            "Pydantic validates input automatically.",
            "Do not call blocking code inside `async def`."
        ],
        "practice_project": "Notes API with token authentication.",
        "interview_questions": [
            {
                "question": "What is dependency injection here?",
                "answer": "`Depends()` supplies shared logic to endpoints."
            },
            {
                "question": "What is ASGI?",
                "answer": "The asynchronous Python server interface."
            }
        ]
    },
    {
        "slug": "flask",
        "name": "Flask",
        "category": "Frameworks",
        "overview": "Lightweight Python web microframework.",
        "roadmap": {
            "beginner": [
                "Routes",
                "Request and response",
                "Jinja templates"
            ],
            "intermediate": [
                "Blueprints",
                "Forms",
                "SQLAlchemy",
                "Sessions"
            ],
            "advanced": [
                "App factory",
                "Testing",
                "Extensions",
                "Deployment"
            ]
        },
        "key_notes": [
            "You choose your own database and authentication libraries.",
            "Blueprints split a large app into modules.",
            "Never enable debug mode in production."
        ],
        "practice_project": "URL shortener.",
        "interview_questions": [
            {
                "question": "Flask vs Django?",
                "answer": "Flask is minimal; Django includes more out of the box."
            },
            {
                "question": "What is a blueprint?",
                "answer": "A reusable group of routes."
            }
        ]
    },
    {
        "slug": "react",
        "name": "React",
        "category": "Frameworks",
        "overview": "JavaScript library for building component-based interfaces.",
        "roadmap": {
            "beginner": [
                "JSX",
                "Components",
                "Props",
                "State"
            ],
            "intermediate": [
                "Hooks",
                "Forms",
                "Lists and keys",
                "Context"
            ],
            "advanced": [
                "Memoisation",
                "Custom hooks",
                "Suspense",
                "Testing"
            ]
        },
        "key_notes": [
            "Never mutate state directly; call the setter.",
            "Give list items stable, unique keys.",
            "useEffect is for syncing with outside systems, not for deriving data."
        ],
        "practice_project": "Weather dashboard using an API.",
        "interview_questions": [
            {
                "question": "Props vs state?",
                "answer": "Props come from the parent; state belongs to the component."
            },
            {
                "question": "What is the virtual DOM?",
                "answer": "An in-memory tree React compares to update the real DOM."
            }
        ]
    },
    {
        "slug": "nextjs",
        "name": "Next.js",
        "category": "Frameworks",
        "overview": "React framework with routing and server rendering.",
        "roadmap": {
            "beginner": [
                "App Router",
                "Pages and layouts",
                "Links"
            ],
            "intermediate": [
                "Server and Client Components",
                "Data fetching",
                "Route Handlers"
            ],
            "advanced": [
                "Caching",
                "Streaming",
                "SEO metadata",
                "Deployment"
            ]
        },
        "key_notes": [
            "In the App Router, components are Server Components by default.",
            "Add `'use client'` for state, effects or browser events.",
            "Folder names define routes."
        ],
        "practice_project": "Blog with dynamic routes.",
        "interview_questions": [
            {
                "question": "SSR vs SSG?",
                "answer": "SSR renders per request; SSG renders at build time."
            },
            {
                "question": "Why Next.js?",
                "answer": "Routing, rendering options and optimisation are built in."
            }
        ]
    },
    {
        "slug": "nodejs",
        "name": "Node.js",
        "category": "Frameworks",
        "overview": "Runtime for running JavaScript outside the browser.",
        "roadmap": {
            "beginner": [
                "Modules",
                "npm",
                "File system",
                "Simple HTTP server"
            ],
            "intermediate": [
                "Events",
                "Streams",
                "Environment variables",
                "async patterns"
            ],
            "advanced": [
                "Clustering",
                "Worker threads",
                "Profiling",
                "Security"
            ]
        },
        "key_notes": [
            "Non-blocking I/O suits many concurrent requests.",
            "CPU-heavy work blocks the event loop; use worker threads.",
            "Commit the lock file for repeatable installs."
        ],
        "practice_project": "File upload service.",
        "interview_questions": [
            {
                "question": "Is Node single-threaded?",
                "answer": "Your JavaScript runs on one main thread; I/O is handled in the background."
            },
            {
                "question": "What is a stream?",
                "answer": "Data processed in chunks."
            }
        ]
    },
    {
        "slug": "express",
        "name": "Express",
        "category": "Frameworks",
        "overview": "Minimal web framework for Node.js.",
        "roadmap": {
            "beginner": [
                "Routing",
                "Request and response",
                "Static files"
            ],
            "intermediate": [
                "Middleware",
                "Validation",
                "Error handling",
                "Database access"
            ],
            "advanced": [
                "Authentication",
                "Rate limiting",
                "Project structure",
                "Testing"
            ]
        },
        "key_notes": [
            "Middleware runs in the order it is registered.",
            "Error handlers take four arguments: `(err, req, res, next)`.",
            "Use `express.json()` to read JSON bodies."
        ],
        "practice_project": "REST API for a to-do app.",
        "interview_questions": [
            {
                "question": "What is next()?",
                "answer": "Passes control to the next middleware."
            },
            {
                "question": "app.use vs app.get?",
                "answer": "use applies to all methods on a path; get only to GET."
            }
        ]
    },
    {
        "slug": "vuejs",
        "name": "Vue.js",
        "category": "Frameworks",
        "overview": "Progressive JavaScript framework for user interfaces.",
        "roadmap": {
            "beginner": [
                "Templates",
                "Directives",
                "Reactivity",
                "Events"
            ],
            "intermediate": [
                "Components",
                "Composition API",
                "Vue Router",
                "computed and watch"
            ],
            "advanced": [
                "Pinia",
                "Composables",
                "Performance"
            ]
        },
        "key_notes": [
            "`v-if` adds or removes elements; `v-show` only hides them.",
            "`ref()` values are accessed with `.value` in script.",
            "computed results are cached until dependencies change."
        ],
        "practice_project": "Shopping cart.",
        "interview_questions": [
            {
                "question": "What is v-model?",
                "answer": "Two-way binding between input and state."
            },
            {
                "question": "computed vs method?",
                "answer": "computed is cached; a method runs on each call."
            }
        ]
    },
    {
        "slug": "angular",
        "name": "Angular",
        "category": "Frameworks",
        "overview": "Full TypeScript framework for large web applications.",
        "roadmap": {
            "beginner": [
                "Components",
                "Templates",
                "Data binding"
            ],
            "intermediate": [
                "Services",
                "Dependency injection",
                "Routing",
                "Forms",
                "HttpClient"
            ],
            "advanced": [
                "Signals",
                "RxJS",
                "Lazy loading",
                "Testing"
            ]
        },
        "key_notes": [
            "Services hold shared logic and are injected where needed.",
            "Standalone components are the modern default.",
            "Unsubscribe from long-lived observables or use the async pipe."
        ],
        "practice_project": "Employee management dashboard.",
        "interview_questions": [
            {
                "question": "What is data binding?",
                "answer": "Keeping the template and component data in step."
            },
            {
                "question": "What is an Observable?",
                "answer": "A stream of values over time."
            }
        ]
    },
    {
        "slug": "spring-boot",
        "name": "Spring Boot",
        "category": "Frameworks",
        "overview": "Java framework for production-ready services with little configuration.",
        "roadmap": {
            "beginner": [
                "Starters",
                "REST controllers",
                "Configuration properties"
            ],
            "intermediate": [
                "Dependency injection",
                "Spring Data JPA",
                "Validation",
                "Exceptions"
            ],
            "advanced": [
                "Spring Security",
                "Actuator",
                "Testing",
                "Microservices"
            ]
        },
        "key_notes": [
            "Layer code as controller, service, repository.",
            "Prefer constructor injection.",
            "Auto-configuration is driven by the dependencies present."
        ],
        "practice_project": "Library REST API.",
        "interview_questions": [
            {
                "question": "What is a bean?",
                "answer": "An object managed by the Spring container."
            },
            {
                "question": "What does @RestController do?",
                "answer": "Marks a class whose methods return response bodies."
            }
        ]
    },
    {
        "slug": "aspnet-core",
        "name": "ASP.NET Core",
        "category": "Frameworks",
        "overview": "Cross-platform .NET framework for web apps and APIs.",
        "roadmap": {
            "beginner": [
                "Minimal APIs",
                "Controllers",
                "Routing"
            ],
            "intermediate": [
                "Dependency injection",
                "Middleware",
                "Entity Framework Core",
                "Configuration"
            ],
            "advanced": [
                "Identity",
                "Caching",
                "Testing",
                "Deployment"
            ]
        },
        "key_notes": [
            "Middleware order matters: authentication comes before authorisation.",
            "Service lifetimes are transient, scoped and singleton.",
            "Keep secrets out of source control."
        ],
        "practice_project": "Product catalogue API.",
        "interview_questions": [
            {
                "question": "Scoped vs singleton?",
                "answer": "Scoped is one per request; singleton is one per app."
            },
            {
                "question": "What is EF Core?",
                "answer": "The .NET object-relational mapper."
            }
        ]
    },
    {
        "slug": "flutter",
        "name": "Flutter",
        "category": "Frameworks",
        "overview": "Google's UI toolkit for cross-platform apps, written in Dart.",
        "roadmap": {
            "beginner": [
                "Dart basics",
                "Widgets",
                "Layouts"
            ],
            "intermediate": [
                "State management",
                "Navigation",
                "HTTP",
                "Local storage"
            ],
            "advanced": [
                "Animations",
                "Platform channels",
                "Performance",
                "Testing"
            ]
        },
        "key_notes": [
            "Everything on screen is a widget.",
            "Use StatefulWidget when the widget's own data changes.",
            "`setState()` triggers a rebuild."
        ],
        "practice_project": "Expense tracker app.",
        "interview_questions": [
            {
                "question": "Hot reload vs restart?",
                "answer": "Reload keeps state; restart resets it."
            },
            {
                "question": "Stateless vs Stateful?",
                "answer": "Only Stateful holds changeable state."
            }
        ]
    },
    {
        "slug": "react-native",
        "name": "React Native",
        "category": "Frameworks",
        "overview": "Builds native mobile apps with React.",
        "roadmap": {
            "beginner": [
                "Core components",
                "Styling",
                "Flexbox"
            ],
            "intermediate": [
                "Navigation",
                "Lists",
                "APIs",
                "Storage"
            ],
            "advanced": [
                "Native modules",
                "Performance",
                "App release"
            ]
        },
        "key_notes": [
            "Use `View` and `Text`, not div and span.",
            "Use `FlatList` for long lists.",
            "Flex direction defaults to column."
        ],
        "practice_project": "News reader app.",
        "interview_questions": [
            {
                "question": "React vs React Native?",
                "answer": "One renders to the DOM; the other to native views."
            },
            {
                "question": "What is Expo?",
                "answer": "A framework and toolset for React Native apps."
            }
        ]
    },
    {
        "slug": "postgresql",
        "name": "PostgreSQL",
        "category": "Databases",
        "overview": "Powerful open-source relational database.",
        "roadmap": {
            "beginner": [
                "Tables",
                "Data types",
                "CRUD"
            ],
            "intermediate": [
                "Joins",
                "Constraints",
                "Indexes",
                "Views"
            ],
            "advanced": [
                "EXPLAIN ANALYZE",
                "JSONB",
                "MVCC",
                "Replication"
            ]
        },
        "key_notes": [
            "JSONB stores queryable JSON.",
            "Index columns used often in filters and joins.",
            "MVCC lets reads and writes proceed concurrently."
        ],
        "practice_project": "Schema for an online course platform.",
        "interview_questions": [
            {
                "question": "What is ACID?",
                "answer": "Atomicity, Consistency, Isolation, Durability."
            },
            {
                "question": "What is a view?",
                "answer": "A saved query used like a table."
            }
        ]
    },
    {
        "slug": "mysql",
        "name": "MySQL",
        "category": "Databases",
        "overview": "Popular open-source relational database for web apps.",
        "roadmap": {
            "beginner": [
                "Databases and tables",
                "CRUD",
                "Data types"
            ],
            "intermediate": [
                "Joins",
                "Keys",
                "Indexes",
                "Stored procedures"
            ],
            "advanced": [
                "InnoDB internals",
                "Replication",
                "Query tuning"
            ]
        },
        "key_notes": [
            "InnoDB, the default engine, supports transactions and foreign keys.",
            "Use `utf8mb4` for full Unicode.",
            "Check slow queries with `EXPLAIN`."
        ],
        "practice_project": "E-commerce order database.",
        "interview_questions": [
            {
                "question": "DELETE vs TRUNCATE?",
                "answer": "DELETE can filter rows; TRUNCATE empties the table."
            },
            {
                "question": "What is a foreign key?",
                "answer": "A column referencing a key in another table."
            }
        ]
    },
    {
        "slug": "sqlite",
        "name": "SQLite",
        "category": "Databases",
        "overview": "Serverless relational database stored in a single file.",
        "roadmap": {
            "beginner": [
                "Creating a database",
                "CRUD",
                "Data types"
            ],
            "intermediate": [
                "Indexes",
                "Transactions",
                "Use from code"
            ],
            "advanced": [
                "WAL mode",
                "Performance",
                "Migrations"
            ]
        },
        "key_notes": [
            "Good for mobile, desktop and prototypes.",
            "Only one writer can write at a time.",
            "Enable foreign keys with `PRAGMA foreign_keys = ON`."
        ],
        "practice_project": "Offline notes app storage.",
        "interview_questions": [
            {
                "question": "When not to use it?",
                "answer": "Heavy concurrent writes from many clients."
            },
            {
                "question": "What is type affinity?",
                "answer": "A column's preferred, not strictly enforced, type."
            }
        ]
    },
    {
        "slug": "mongodb",
        "name": "MongoDB",
        "category": "Databases",
        "overview": "Document database storing JSON-like BSON.",
        "roadmap": {
            "beginner": [
                "Documents",
                "Collections",
                "CRUD"
            ],
            "intermediate": [
                "Query operators",
                "Indexes",
                "Schema design"
            ],
            "advanced": [
                "Aggregation pipeline",
                "Replica sets",
                "Sharding"
            ]
        },
        "key_notes": [
            "Embed data read together; reference data that grows without limit.",
            "A document is limited to 16 MB.",
            "`_id` is unique in each collection."
        ],
        "practice_project": "Blog with posts and comments.",
        "interview_questions": [
            {
                "question": "SQL vs MongoDB?",
                "answer": "Tables with fixed schema versus flexible documents."
            },
            {
                "question": "What is sharding?",
                "answer": "Splitting data across servers."
            }
        ]
    },
    {
        "slug": "redis",
        "name": "Redis",
        "category": "Databases",
        "overview": "In-memory key-value store used for caching and messaging.",
        "roadmap": {
            "beginner": [
                "Strings",
                "Lists",
                "Sets",
                "Hashes"
            ],
            "intermediate": [
                "TTL",
                "Sorted sets",
                "Caching patterns",
                "Pub/Sub"
            ],
            "advanced": [
                "Persistence",
                "Streams",
                "Cluster",
                "Eviction"
            ]
        },
        "key_notes": [
            "Set expiry on cached keys.",
            "Sorted sets suit leaderboards.",
            "Persistence uses RDB snapshots or an append-only file."
        ],
        "practice_project": "API rate limiter.",
        "interview_questions": [
            {
                "question": "Why is it fast?",
                "answer": "Data is held in memory."
            },
            {
                "question": "What is cache-aside?",
                "answer": "Read the cache first, then the database, then fill the cache."
            }
        ]
    },
    {
        "slug": "cassandra",
        "name": "Cassandra",
        "category": "Databases",
        "overview": "Distributed wide-column database for very high write volume.",
        "roadmap": {
            "beginner": [
                "Keyspaces",
                "Tables",
                "CQL"
            ],
            "intermediate": [
                "Partition keys",
                "Clustering columns",
                "Data modelling"
            ],
            "advanced": [
                "Consistency levels",
                "Replication",
                "Compaction",
                "Tombstones"
            ]
        },
        "key_notes": [
            "Design tables around queries.",
            "Joins are not supported; denormalise.",
            "The partition key decides which nodes hold the data."
        ],
        "practice_project": "Sensor time-series store.",
        "interview_questions": [
            {
                "question": "What is tunable consistency?",
                "answer": "Choosing how many replicas must respond."
            },
            {
                "question": "What is a tombstone?",
                "answer": "A marker for deleted data."
            }
        ]
    },
    {
        "slug": "dynamodb",
        "name": "DynamoDB",
        "category": "Databases",
        "overview": "AWS managed NoSQL key-value and document database.",
        "roadmap": {
            "beginner": [
                "Tables",
                "Items",
                "Primary keys"
            ],
            "intermediate": [
                "Query vs Scan",
                "Secondary indexes",
                "Capacity modes"
            ],
            "advanced": [
                "Single-table design",
                "Streams",
                "Transactions"
            ]
        },
        "key_notes": [
            "Plan access patterns first.",
            "Query by key; Scan reads the whole table and is costly.",
            "An item is limited to 400 KB."
        ],
        "practice_project": "Serverless to-do backend.",
        "interview_questions": [
            {
                "question": "Partition vs sort key?",
                "answer": "Partition places the item; sort orders items within it."
            },
            {
                "question": "What is a GSI?",
                "answer": "An index with a different key from the table."
            }
        ]
    },
    {
        "slug": "elasticsearch",
        "name": "Elasticsearch",
        "category": "Databases",
        "overview": "Distributed search and analytics engine.",
        "roadmap": {
            "beginner": [
                "Documents",
                "Indices",
                "Basic search"
            ],
            "intermediate": [
                "Mappings",
                "Analyzers",
                "Query DSL"
            ],
            "advanced": [
                "Aggregations",
                "Shards and replicas",
                "Relevance tuning"
            ]
        },
        "key_notes": [
            "An inverted index maps terms to documents.",
            "`text` fields are analysed; `keyword` fields match exactly.",
            "Usually used beside a primary database."
        ],
        "practice_project": "Job search with filters.",
        "interview_questions": [
            {
                "question": "match vs term?",
                "answer": "match analyses the input; term looks for the exact value."
            },
            {
                "question": "What is a shard?",
                "answer": "A piece of an index."
            }
        ]
    },
    {
        "slug": "git",
        "name": "Git",
        "category": "Tools",
        "overview": "Distributed version control system.",
        "roadmap": {
            "beginner": [
                "init, clone, add, commit, log"
            ],
            "intermediate": [
                "Branches",
                "Merge",
                "Conflicts",
                "Remotes"
            ],
            "advanced": [
                "Rebase",
                "Cherry-pick",
                "Reflog",
                "Bisect"
            ]
        },
        "key_notes": [
            "Commit small, related changes with clear messages.",
            "Do not rebase history that others share.",
            "`git revert` undoes safely by adding a new commit."
        ],
        "practice_project": "Practise a feature branch and resolve a conflict.",
        "interview_questions": [
            {
                "question": "fetch vs pull?",
                "answer": "pull is fetch plus integration."
            },
            {
                "question": "merge vs rebase?",
                "answer": "Merge keeps history; rebase rewrites it in a line."
            }
        ]
    },
    {
        "slug": "github",
        "name": "GitHub",
        "category": "Tools",
        "overview": "Platform for hosting Git repositories and collaborating.",
        "roadmap": {
            "beginner": [
                "Repositories",
                "README",
                "Push and pull"
            ],
            "intermediate": [
                "Forks",
                "Pull requests",
                "Issues",
                "Code review"
            ],
            "advanced": [
                "Actions",
                "Branch protection",
                "Releases"
            ]
        },
        "key_notes": [
            "A good README improves your portfolio.",
            "Never commit passwords or keys.",
            "Workflows live in `.github/workflows`."
        ],
        "practice_project": "Add automated tests to a repo with Actions.",
        "interview_questions": [
            {
                "question": "Git vs GitHub?",
                "answer": "Git is the tool; GitHub hosts repositories."
            },
            {
                "question": "Fork vs clone?",
                "answer": "Fork copies on GitHub; clone copies to your machine."
            }
        ]
    },
    {
        "slug": "docker",
        "name": "Docker",
        "category": "Tools",
        "overview": "Packages applications into portable containers.",
        "roadmap": {
            "beginner": [
                "Images",
                "Containers",
                "run, ps, stop"
            ],
            "intermediate": [
                "Dockerfile",
                "Volumes",
                "Networks",
                "Compose"
            ],
            "advanced": [
                "Multi-stage builds",
                "Image security",
                "Optimisation"
            ]
        },
        "key_notes": [
            "An image is the template; a container is a running instance.",
            "Use volumes for data that must persist.",
            "Order Dockerfile steps to benefit from layer caching."
        ],
        "practice_project": "Containerise an app and its database.",
        "interview_questions": [
            {
                "question": "Container vs VM?",
                "answer": "Containers share the host kernel; VMs run their own OS."
            },
            {
                "question": "What is Compose?",
                "answer": "A file-based way to run multiple containers."
            }
        ]
    },
    {
        "slug": "kubernetes",
        "name": "Kubernetes",
        "category": "Tools",
        "overview": "Orchestrates containers across a cluster.",
        "roadmap": {
            "beginner": [
                "Pods",
                "Deployments",
                "Services",
                "kubectl"
            ],
            "intermediate": [
                "ConfigMaps",
                "Secrets",
                "Ingress",
                "Volumes"
            ],
            "advanced": [
                "Autoscaling",
                "RBAC",
                "Helm",
                "Monitoring"
            ]
        },
        "key_notes": [
            "You declare a desired state and controllers maintain it.",
            "Services give pods a stable address.",
            "Secrets are only base64-encoded by default."
        ],
        "practice_project": "Deploy a web app with three replicas.",
        "interview_questions": [
            {
                "question": "What is a Pod?",
                "answer": "The smallest deployable unit."
            },
            {
                "question": "Readiness vs liveness?",
                "answer": "Readiness controls traffic; liveness triggers restarts."
            }
        ]
    },
    {
        "slug": "linux",
        "name": "Linux",
        "category": "Tools",
        "overview": "Open-source operating system that runs most servers.",
        "roadmap": {
            "beginner": [
                "Navigation",
                "Files",
                "Permissions"
            ],
            "intermediate": [
                "Processes",
                "Pipes",
                "Package managers",
                "SSH"
            ],
            "advanced": [
                "Shell scripting",
                "systemd",
                "Networking",
                "Logs"
            ]
        },
        "key_notes": [
            "`chmod 755` gives owner all rights, others read and execute.",
            "Pipes chain commands: `ps aux | grep python`",
            "Use sudo only when needed."
        ],
        "practice_project": "Write a backup script and schedule it with cron.",
        "interview_questions": [
            {
                "question": "What is a process?",
                "answer": "A running program."
            },
            {
                "question": "Hard vs soft link?",
                "answer": "Hard points to the data; soft points to a path."
            }
        ]
    },
    {
        "slug": "aws",
        "name": "AWS",
        "category": "Tools",
        "overview": "Amazon's cloud platform.",
        "roadmap": {
            "beginner": [
                "Regions",
                "IAM",
                "EC2",
                "S3"
            ],
            "intermediate": [
                "VPC",
                "RDS",
                "Lambda",
                "CloudWatch"
            ],
            "advanced": [
                "Auto scaling",
                "Infrastructure as code",
                "Cost control"
            ]
        },
        "key_notes": [
            "Give each identity least privilege.",
            "Protect the root account with MFA.",
            "Set billing alerts before experimenting."
        ],
        "practice_project": "Host a static site on S3 with CloudFront.",
        "interview_questions": [
            {
                "question": "EC2 vs Lambda?",
                "answer": "Virtual server versus event-driven functions."
            },
            {
                "question": "What is S3?",
                "answer": "Object storage."
            }
        ]
    },
    {
        "slug": "azure",
        "name": "Azure",
        "category": "Tools",
        "overview": "Microsoft's cloud platform.",
        "roadmap": {
            "beginner": [
                "Subscriptions",
                "Resource groups",
                "Virtual Machines"
            ],
            "intermediate": [
                "App Service",
                "Blob Storage",
                "Azure SQL",
                "Entra ID"
            ],
            "advanced": [
                "AKS",
                "Functions",
                "Monitor",
                "Governance"
            ]
        },
        "key_notes": [
            "Resource groups manage related resources together.",
            "Entra ID handles identity.",
            "Delete unused resource groups to avoid charges."
        ],
        "practice_project": "Deploy a web app on App Service.",
        "interview_questions": [
            {
                "question": "IaaS vs PaaS?",
                "answer": "IaaS rents infrastructure; PaaS also manages the platform."
            },
            {
                "question": "What is Blob Storage?",
                "answer": "Storage for unstructured objects."
            }
        ]
    },
    {
        "slug": "gcp",
        "name": "GCP",
        "category": "Tools",
        "overview": "Google Cloud Platform.",
        "roadmap": {
            "beginner": [
                "Projects",
                "IAM",
                "Compute Engine",
                "Cloud Storage"
            ],
            "intermediate": [
                "Cloud Run",
                "Cloud SQL",
                "Pub/Sub"
            ],
            "advanced": [
                "GKE",
                "BigQuery",
                "Monitoring"
            ]
        },
        "key_notes": [
            "Resources are organised into projects.",
            "Cloud Run runs containers and can scale to zero.",
            "BigQuery is a serverless data warehouse."
        ],
        "practice_project": "Deploy a container to Cloud Run.",
        "interview_questions": [
            {
                "question": "What is Pub/Sub?",
                "answer": "Asynchronous messaging between services."
            },
            {
                "question": "What is a service account?",
                "answer": "An identity for applications."
            }
        ]
    },
    {
        "slug": "jenkins",
        "name": "Jenkins",
        "category": "Tools",
        "overview": "Open-source automation server for CI/CD.",
        "roadmap": {
            "beginner": [
                "Installation",
                "Jobs",
                "Builds"
            ],
            "intermediate": [
                "Pipelines",
                "Jenkinsfile",
                "Plugins",
                "Triggers"
            ],
            "advanced": [
                "Agents",
                "Shared libraries",
                "Security"
            ]
        },
        "key_notes": [
            "Keep the Jenkinsfile in version control.",
            "Store secrets in the credentials store.",
            "Typical stages are build, test and deploy."
        ],
        "practice_project": "Pipeline that tests on every push.",
        "interview_questions": [
            {
                "question": "CI vs CD?",
                "answer": "CI merges and tests often; CD automates delivery."
            },
            {
                "question": "What is an agent?",
                "answer": "A machine that runs builds."
            }
        ]
    },
    {
        "slug": "terraform",
        "name": "Terraform",
        "category": "Tools",
        "overview": "Infrastructure as code tool using HCL.",
        "roadmap": {
            "beginner": [
                "Providers",
                "Resources",
                "init, plan, apply"
            ],
            "intermediate": [
                "Variables",
                "Outputs",
                "State",
                "Modules"
            ],
            "advanced": [
                "Remote state",
                "Workspaces",
                "CI integration"
            ]
        },
        "key_notes": [
            "Review the plan before applying.",
            "State can contain secrets; protect it.",
            "Lock shared state to prevent clashes."
        ],
        "practice_project": "Provision a VM and storage.",
        "interview_questions": [
            {
                "question": "What is state?",
                "answer": "The record linking configuration to real resources."
            },
            {
                "question": "What is a module?",
                "answer": "A reusable group of resources."
            }
        ]
    },
    {
        "slug": "postman",
        "name": "Postman",
        "category": "Tools",
        "overview": "Tool for testing and documenting APIs.",
        "roadmap": {
            "beginner": [
                "Requests",
                "Methods",
                "Headers",
                "Bodies"
            ],
            "intermediate": [
                "Collections",
                "Environments",
                "Variables"
            ],
            "advanced": [
                "Test scripts",
                "Collection runs",
                "Mock servers"
            ]
        },
        "key_notes": [
            "Keep base URLs and tokens in variables.",
            "Check status code and response body.",
            "Do not share collections containing secrets."
        ],
        "practice_project": "Test suite for a to-do API.",
        "interview_questions": [
            {
                "question": "What is a collection?",
                "answer": "A saved group of requests."
            },
            {
                "question": "401 vs 403?",
                "answer": "401 is not authenticated; 403 is not permitted."
            }
        ]
    },
    {
        "slug": "vite",
        "name": "Vite",
        "category": "Tools",
        "overview": "Fast front-end development server and build tool.",
        "roadmap": {
            "beginner": [
                "Creating a project",
                "Dev server",
                "Build"
            ],
            "intermediate": [
                "Config file",
                "Plugins",
                "Environment variables"
            ],
            "advanced": [
                "Code splitting",
                "Library mode",
                "Build tuning"
            ]
        },
        "key_notes": [
            "Development serves native ES modules with hot replacement.",
            "Client variables need the `VITE_` prefix and are public.",
            "`vite preview` checks the production build locally."
        ],
        "practice_project": "Scaffold and deploy a React app.",
        "interview_questions": [
            {
                "question": "Why is it fast to start?",
                "answer": "It transforms source files on demand."
            },
            {
                "question": "What is HMR?",
                "answer": "Updating changed modules without a full reload."
            }
        ]
    },
    {
        "slug": "webpack",
        "name": "Webpack",
        "category": "Tools",
        "overview": "Configurable module bundler for JavaScript applications.",
        "roadmap": {
            "beginner": [
                "Entry",
                "Output",
                "Mode"
            ],
            "intermediate": [
                "Loaders",
                "Plugins",
                "Dev server"
            ],
            "advanced": [
                "Code splitting",
                "Tree shaking",
                "Caching"
            ]
        },
        "key_notes": [
            "Loaders transform files; plugins affect the whole build.",
            "Content hashes in filenames help browser caching.",
            "Production mode enables optimisations."
        ],
        "practice_project": "Configure a bundle for JS and CSS.",
        "interview_questions": [
            {
                "question": "What is a dependency graph?",
                "answer": "The map of modules reachable from the entry."
            },
            {
                "question": "What is tree shaking?",
                "answer": "Removing unused exports."
            }
        ]
    },
    {
        "slug": "dsa",
        "name": "Data Structures & Algorithms",
        "category": "Concepts",
        "overview": "Organising data and solving problems efficiently.",
        "roadmap": {
            "beginner": [
                "Big-O",
                "Arrays",
                "Strings",
                "Linear and binary search"
            ],
            "intermediate": [
                "Linked lists",
                "Stacks",
                "Queues",
                "Hash tables",
                "Sorting",
                "Recursion"
            ],
            "advanced": [
                "Trees",
                "Heaps",
                "Graphs",
                "Dynamic programming",
                "Greedy"
            ]
        },
        "key_notes": [
            "Binary search is O(log n) and needs sorted data.",
            "Stack is last-in first-out; queue is first-in first-out.",
            "BFS finds shortest paths in unweighted graphs."
        ],
        "practice_project": "Solve problems pattern by pattern and record each approach.",
        "interview_questions": [
            {
                "question": "Array vs linked list?",
                "answer": "Arrays give fast indexing; lists give cheap insertion at a known node."
            },
            {
                "question": "What is dynamic programming?",
                "answer": "Reusing answers to overlapping subproblems."
            }
        ]
    },
    {
        "slug": "oop",
        "name": "Object-Oriented Programming",
        "category": "Concepts",
        "overview": "Designing programs around objects with data and behaviour.",
        "roadmap": {
            "beginner": [
                "Classes",
                "Objects",
                "Constructors"
            ],
            "intermediate": [
                "Encapsulation",
                "Inheritance",
                "Polymorphism",
                "Abstraction"
            ],
            "advanced": [
                "SOLID",
                "Composition",
                "Design patterns"
            ]
        },
        "key_notes": [
            "Encapsulation hides internal state behind methods.",
            "Prefer composition when there is no true is-a relationship.",
            "Polymorphism lets one interface have many behaviours."
        ],
        "practice_project": "Model a parking lot.",
        "interview_questions": [
            {
                "question": "Overloading vs overriding?",
                "answer": "Same name with different parameters versus redefining in a subclass."
            },
            {
                "question": "What is abstraction?",
                "answer": "Exposing what a thing does while hiding how."
            }
        ]
    },
    {
        "slug": "database-design",
        "name": "Database Design",
        "category": "Concepts",
        "overview": "Structuring data for accuracy and performance.",
        "roadmap": {
            "beginner": [
                "Entities",
                "Attributes",
                "Keys"
            ],
            "intermediate": [
                "Relationships",
                "ER diagrams",
                "Normalisation"
            ],
            "advanced": [
                "Index strategy",
                "Denormalisation",
                "Partitioning"
            ]
        },
        "key_notes": [
            "1NF atomic values; 2NF no partial dependency; 3NF no transitive dependency.",
            "Many-to-many needs a junction table.",
            "Enforce rules with constraints."
        ],
        "practice_project": "ER diagram for a college system.",
        "interview_questions": [
            {
                "question": "Why normalise?",
                "answer": "To reduce redundancy and update anomalies."
            },
            {
                "question": "What is a composite key?",
                "answer": "A key of two or more columns."
            }
        ]
    },
    {
        "slug": "system-design",
        "name": "System Design",
        "category": "Concepts",
        "overview": "Planning software that scales and stays reliable.",
        "roadmap": {
            "beginner": [
                "Client-server",
                "HTTP",
                "Databases"
            ],
            "intermediate": [
                "Load balancing",
                "Caching",
                "Queues",
                "Replication"
            ],
            "advanced": [
                "Sharding",
                "CAP theorem",
                "Fault tolerance"
            ]
        },
        "key_notes": [
            "Clarify requirements and estimate load first.",
            "Stateless services scale horizontally more easily.",
            "During a network partition, choose consistency or availability."
        ],
        "practice_project": "Design a URL shortener.",
        "interview_questions": [
            {
                "question": "Vertical vs horizontal scaling?",
                "answer": "Bigger machine versus more machines."
            },
            {
                "question": "What does a queue solve?",
                "answer": "It decouples producers and consumers and absorbs spikes."
            }
        ]
    },
    {
        "slug": "rest-apis",
        "name": "REST APIs",
        "category": "Concepts",
        "overview": "Web API style based on resources and HTTP.",
        "roadmap": {
            "beginner": [
                "Methods",
                "Status codes",
                "JSON"
            ],
            "intermediate": [
                "Resource naming",
                "Pagination",
                "Authentication",
                "Validation"
            ],
            "advanced": [
                "Versioning",
                "Rate limiting",
                "Idempotency",
                "OpenAPI"
            ]
        },
        "key_notes": [
            "Use nouns in paths: `GET /students/5`",
            "PUT and DELETE are idempotent; POST generally is not.",
            "201 created, 400 bad request, 404 not found, 500 server error."
        ],
        "practice_project": "Documented API for a library.",
        "interview_questions": [
            {
                "question": "PUT vs PATCH?",
                "answer": "Replace versus partial update."
            },
            {
                "question": "What is stateless?",
                "answer": "Each request carries what is needed to handle it."
            }
        ]
    },
    {
        "slug": "microservices",
        "name": "Microservices",
        "category": "Concepts",
        "overview": "Building an application as small independent services.",
        "roadmap": {
            "beginner": [
                "Monolith vs services",
                "Service boundaries"
            ],
            "intermediate": [
                "API gateway",
                "Messaging",
                "Database per service"
            ],
            "advanced": [
                "Saga",
                "Circuit breaker",
                "Tracing",
                "Service discovery"
            ]
        },
        "key_notes": [
            "Start with a monolith unless there is a clear reason to split.",
            "Services should own their data.",
            "Use timeouts and retries with backoff."
        ],
        "practice_project": "Split an order and payment system.",
        "interview_questions": [
            {
                "question": "Main drawback?",
                "answer": "Added operational and network complexity."
            },
            {
                "question": "What is a saga?",
                "answer": "Local transactions with compensating steps."
            }
        ]
    },
    {
        "slug": "web-security",
        "name": "Web Security",
        "category": "Concepts",
        "overview": "Protecting web applications and their users.",
        "roadmap": {
            "beginner": [
                "HTTPS",
                "Passwords",
                "Input validation"
            ],
            "intermediate": [
                "OWASP Top 10",
                "XSS",
                "CSRF",
                "SQL injection"
            ],
            "advanced": [
                "OAuth",
                "Content Security Policy",
                "Threat modelling"
            ]
        },
        "key_notes": [
            "Validate on the server, never only in the browser.",
            "Use parameterised queries and escape output.",
            "Hash passwords with bcrypt or Argon2."
        ],
        "practice_project": "Audit and harden your own demo app.",
        "interview_questions": [
            {
                "question": "Authentication vs authorisation?",
                "answer": "Who you are versus what you may do."
            },
            {
                "question": "What is XSS?",
                "answer": "Injected script running in another user's browser."
            }
        ]
    },
    {
        "slug": "technical-communication",
        "name": "Technical Communication",
        "category": "Soft Skills",
        "overview": "Explaining technical ideas clearly to different audiences.",
        "roadmap": {
            "beginner": [
                "Clear writing",
                "Active listening",
                "Asking questions"
            ],
            "intermediate": [
                "Documentation",
                "Bug reports",
                "Presentations"
            ],
            "advanced": [
                "Design proposals",
                "Explaining trade-offs",
                "Feedback"
            ]
        },
        "key_notes": [
            "Lead with the main point, then details.",
            "Match vocabulary to the listener.",
            "A bug report needs steps, expected result and actual result."
        ],
        "practice_project": "Write a README and explain the project in three minutes.",
        "interview_questions": [
            {
                "question": "Explain an API to a non-technical person.",
                "answer": "A waiter who takes your order to the kitchen and brings back food."
            },
            {
                "question": "How do you handle a misunderstanding?",
                "answer": "Restate it, check understanding and give an example."
            }
        ]
    },
    {
        "slug": "problem-solving",
        "name": "Problem Solving",
        "category": "Soft Skills",
        "overview": "Breaking down problems and finding workable solutions.",
        "roadmap": {
            "beginner": [
                "Define the problem",
                "Gather facts",
                "Split it up"
            ],
            "intermediate": [
                "Debugging",
                "Root cause analysis",
                "Comparing options"
            ],
            "advanced": [
                "Trade-offs",
                "Prioritisation",
                "Decisions under uncertainty"
            ]
        },
        "key_notes": [
            "Reproduce a bug before fixing it.",
            "Change one thing at a time.",
            "Verify the fix and note the cause."
        ],
        "practice_project": "Keep a debugging journal.",
        "interview_questions": [
            {
                "question": "Describe a hard problem you solved.",
                "answer": "Use Situation, Task, Action, Result."
            },
            {
                "question": "What if you are stuck?",
                "answer": "Simplify, check assumptions, research, then ask with details."
            }
        ]
    },
    {
        "slug": "team-collaboration",
        "name": "Team Collaboration",
        "category": "Soft Skills",
        "overview": "Working well with others toward a shared goal.",
        "roadmap": {
            "beginner": [
                "Respect",
                "Reliability",
                "Sharing updates"
            ],
            "intermediate": [
                "Code review",
                "Agile and Scrum",
                "Conflict handling"
            ],
            "advanced": [
                "Mentoring",
                "Facilitation",
                "Cross-team work"
            ]
        },
        "key_notes": [
            "Raise blockers early.",
            "Review the code, not the person.",
            "Agree roles and deadlines in writing."
        ],
        "practice_project": "Build a small project with a task board and reviews.",
        "interview_questions": [
            {
                "question": "How do you handle disagreement?",
                "answer": "Listen, compare against goals, agree and commit."
            },
            {
                "question": "What is a stand-up?",
                "answer": "A short update on progress, plans and blockers."
            }
        ]
    },
    {
        "slug": "time-management",
        "name": "Time Management",
        "category": "Soft Skills",
        "overview": "Planning time so important work gets done.",
        "roadmap": {
            "beginner": [
                "To-do lists",
                "Deadlines",
                "Removing distractions"
            ],
            "intermediate": [
                "Priority matrix",
                "Time blocking",
                "Pomodoro"
            ],
            "advanced": [
                "Estimation",
                "Buffers",
                "Saying no",
                "Weekly review"
            ]
        },
        "key_notes": [
            "Separate urgent from important.",
            "Split large tasks into pieces you can finish in one sitting.",
            "Leave buffer for surprises."
        ],
        "practice_project": "Plan one week and compare plan with reality.",
        "interview_questions": [
            {
                "question": "How do you handle two deadlines?",
                "answer": "Rank by impact and due date, then tell people early."
            },
            {
                "question": "What is Pomodoro?",
                "answer": "About 25 minutes of focus followed by a short break."
            }
        ]
    }
]

STUDY_NOTES_BY_SLUG: Dict[str, dict] = {
    item["slug"]: item for item in STUDY_NOTES_DATA
}


def get_study_notes_for_skill(slug: Optional[str]) -> Optional[dict]:
    """Return structured written study notes for a skill slug, or None if absent."""
    if not slug:
        return None
    normalized = slug.strip().lower()
    entry = STUDY_NOTES_BY_SLUG.get(normalized)
    if not entry:
        return None
    return deepcopy(entry)


def list_study_notes(
    category: Optional[str] = None,
    query: Optional[str] = None,
) -> List[dict]:
    """Filter curated study notes deterministically by category and search query."""
    cat_filter = category.strip().lower() if category else ""
    q_filter = query.strip().lower() if query else ""
    results: List[dict] = []
    for item in STUDY_NOTES_DATA:
        if cat_filter and item["category"].lower() != cat_filter:
            continue
        if q_filter:
            haystack = " ".join(
                [item["slug"], item["name"], item["category"], item["overview"]]
            ).lower()
            if q_filter not in haystack:
                continue
        results.append(deepcopy(item))
    return results
