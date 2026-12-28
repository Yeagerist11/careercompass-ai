"""Immutable first edition. Publish a new version for any content or threshold change."""

BANKS = {
    "python": [
        (
            "Collections",
            "Which built-in collection stores unique hashable elements?",
            ["list", "set", "tuple", "str"],
            "B",
            "A set keeps one copy of each distinct hashable element.",
        ),
        (
            "Iteration",
            "What does enumerate(items) yield by default?",
            ["Index and item pairs", "Items in sorted order", "Only item counts", "Only unique items"],
            "A",
            "enumerate pairs each element with a counter starting at zero.",
        ),
        (
            "Functions",
            "When is a default argument expression evaluated?",
            ["On each call", "On the first call", "When the function is defined", "When the argument is printed"],
            "C",
            "Defaults are evaluated at definition time, so a mutable default can be shared across calls.",
        ),
        (
            "Exceptions",
            "Which clause handles a raised ValueError in a try statement?",
            ["else", "finally", "with", "except ValueError"],
            "D",
            "A matching except clause handles the exception. finally runs during cleanup.",
        ),
        (
            "Dictionaries",
            "For a missing key, what does data.get(key) return without a fallback?",
            ["None", "False", "An empty list", "A KeyError object"],
            "A",
            "dict.get returns None by default when the key is absent.",
        ),
    ],
    "sql": [
        (
            "Joins",
            "Which join keeps all rows from the left table, even without a match?",
            ["INNER JOIN", "CROSS JOIN", "LEFT JOIN", "RIGHT JOIN"],
            "C",
            "A left join fills unmatched right-side columns with NULL.",
        ),
        (
            "Aggregation",
            "Which clause filters groups after aggregation?",
            ["WHERE", "HAVING", "ORDER BY", "DISTINCT"],
            "B",
            "HAVING tests group results, while WHERE filters rows before grouping.",
        ),
        (
            "Nulls",
            "Which predicate finds rows where email is NULL?",
            ["email = NULL", "email <> NULL", "email = ''", "email IS NULL"],
            "D",
            "IS NULL tests for missing values. Equality comparisons with NULL produce unknown.",
        ),
        (
            "Counting",
            "What does COUNT(*) count in a group?",
            ["All rows", "Distinct values only", "Non-null columns", "Only rows with a primary key"],
            "A",
            "COUNT(*) includes rows even if some column values are NULL.",
        ),
        (
            "Transactions",
            "Which statement discards uncommitted changes in a transaction?",
            ["COMMIT", "ROLLBACK", "GRANT", "SELECT"],
            "B",
            "ROLLBACK undoes changes made within the current transaction.",
        ),
    ],
    "machine-learning": [
        (
            "Evaluation",
            "Which split should be reserved for final evaluation after tuning?",
            ["Training", "Validation", "Test", "A duplicate of training"],
            "C",
            "A held-out test set estimates performance on data unused during model selection.",
        ),
        (
            "Classification",
            "Which metric measures the fraction of predicted positives that are true positives?",
            ["Recall", "Precision", "Specificity", "Mean squared error"],
            "B",
            "Precision divides true positives by all predicted positives.",
        ),
        (
            "Overfitting",
            "Which pattern suggests overfitting on comparable training and validation data?",
            [
                "Both errors decrease",
                "Both errors stay high",
                "Both errors are low",
                "Training error falls while validation error rises",
            ],
            "D",
            "The model increasingly fits training details that fail to generalize.",
        ),
        (
            "Preprocessing",
            "Where should a scaler be fitted before evaluating a held-out test set?",
            ["Training data only", "Test data only", "All data together", "Each test row separately"],
            "A",
            "Training-only statistics avoid leaking test information into preprocessing.",
        ),
        (
            "Regression",
            "Which task is a regression problem?",
            [
                "Categorizing emails",
                "Predicting a continuous house price",
                "Grouping customers",
                "Recognizing handwritten digits",
            ],
            "B",
            "Regression predicts numeric quantities such as price.",
        ),
    ],
    "git": [
        (
            "Staging",
            "What does git add normally update?",
            ["The remote branch", "The commit log", "The index", "The remote URL"],
            "C",
            "The index holds staged content for the next commit.",
        ),
        (
            "History",
            "Which command displays commit history?",
            ["git log", "git status", "git init", "git add"],
            "A",
            "git log lists commits reachable from the selected revision.",
        ),
        (
            "Branches",
            "Which command creates and switches to a new branch named feature?",
            ["git branch feature", "git fetch feature", "git tag feature", "git switch -c feature"],
            "D",
            "The -c option creates the branch before switching to it.",
        ),
        (
            "Remotes",
            "Which command downloads remote changes without integrating them into the current branch?",
            ["git merge", "git fetch", "git push", "git commit"],
            "B",
            "fetch updates remote-tracking references without merging into the current branch.",
        ),
        (
            "Review",
            "Which command shows staged changes relative to HEAD?",
            ["git diff --staged", "git diff", "git remote -v", "git branch"],
            "A",
            "The staged diff compares the index to the current commit.",
        ),
    ],
    "docker": [
        (
            "Images",
            "Which Dockerfile instruction selects a base image for a build stage?",
            ["COPY", "FROM", "EXPOSE", "CMD"],
            "B",
            "FROM begins a build stage using a specified base image.",
        ),
        (
            "Storage",
            "What can keep application data after a container is removed?",
            ["A container label", "A running process", "A named volume", "An exposed port"],
            "C",
            "Named volumes have a lifecycle independent of the container.",
        ),
        (
            "Networking",
            "What does -p 8080:80 publish in docker run?",
            [
                "Host port 8080 to container port 80",
                "Host port 80 to container port 8080",
                "Two container ports only",
                "A private volume",
            ],
            "A",
            "Port publishing uses host port followed by container port.",
        ),
        (
            "Build context",
            "Which file excludes paths from the Docker build context?",
            ["Dockerfile", "compose.yaml", ".env", ".dockerignore"],
            "D",
            "Docker reads .dockerignore to exclude matching files from the context.",
        ),
        (
            "Containers",
            "What is a container created from?",
            ["A volume", "An image", "A network", "A registry account"],
            "B",
            "A container is an instance of an image with its own runtime configuration.",
        ),
    ],
    "rest-api": [
        (
            "HTTP methods",
            "Which method retrieves a resource representation without requesting a state change?",
            ["POST", "PATCH", "GET", "DELETE"],
            "C",
            "GET is a safe method intended to retrieve a representation.",
        ),
        (
            "Status codes",
            "Which status indicates successful creation of a resource?",
            ["201", "204", "404", "409"],
            "A",
            "201 Created signals that the request created a resource.",
        ),
        (
            "Idempotency",
            "Which method replaces a resource at a known URI and is defined as idempotent?",
            ["POST", "CONNECT", "OPTIONS", "PUT"],
            "D",
            "Repeating an identical PUT has the same intended effect as one request.",
        ),
        (
            "Caching",
            "Which response header supplies a validator for a later If-None-Match request?",
            ["Location", "ETag", "Accept", "Content-Type"],
            "B",
            "An ETag identifies a representation version for conditional requests.",
        ),
        (
            "Concurrency",
            "Which request header can prevent overwriting a resource changed since it was read?",
            ["If-Match", "Accept-Language", "User-Agent", "Content-Length"],
            "A",
            "If-Match checks the current entity tag before applying a conditional update.",
        ),
    ],
}


def seed(Assessment, Question, Skill, using="default"):
    for slug, rows in BANKS.items():
        skill = Skill.objects.using(using).get(slug=slug)
        assessment, created = Assessment.objects.using(using).get_or_create(
            skill=skill,
            version=1,
            defaults={"title": skill.name, "description": "Five foundational knowledge questions."},
        )
        if not created:
            continue
        questions = []
        for position, (topic, prompt, choices, correct, explanation) in enumerate(rows, 1):
            options = [{"key": key, "text": text} for key, text in zip("ABCDEF", choices, strict=False)]
            if (
                not 2 <= len(choices) <= 6
                or not 1 <= len(prompt) <= 1000
                or not 1 <= len(topic) <= 100
                or len(set(choices)) != len(choices)
                or correct not in {x["key"] for x in options}
                or any(not text or len(text) > 300 for text in choices)
                or not explanation
            ):
                raise ValueError(f"Invalid question in {slug} at position {position}")
            questions.append(
                Question(
                    assessment=assessment,
                    position=position,
                    topic=topic,
                    prompt=prompt,
                    options=options,
                    correct_option_key=correct,
                    explanation=explanation,
                )
            )
        Question.objects.using(using).bulk_create(questions)
