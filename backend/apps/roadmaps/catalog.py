"""Original practice briefs. Prerequisites apply only when both skills are job gaps."""

VERSION = "practice-v1"
SESSION_MINUTES = 30

# Skill slug: (prerequisites, study topic, practice exercise, small project).
CATALOG = {
    "python": (
        (),
        "Collections and iteration",
        "Compare lists, sets and dictionaries using a list of repeated product names.",
        "Build a small inventory summary that counts items and reports duplicates.",
    ),
    "sql": (
        (),
        "Filtering, joins and grouping",
        "Use sample orders and customers to compare an inner join with a left join.",
        "Draft a sales report that includes customers with no orders and totals by region.",
    ),
    "git": (
        (),
        "Staging, commits and branches",
        "In a local practice repository, stage one change and inspect the staged diff before committing.",
        "Create a feature branch for a README update, review its diff and merge it locally.",
    ),
    "docker": (
        (),
        "Images, containers and volumes",
        "Sketch the lifecycle of an image, a container and its named volume. Identify what survives removal.",
        "Draft a Dockerfile and a port and storage plan for a small local web service.",
    ),
    "rest-api": (
        (),
        "HTTP resources and methods",
        "Map create, read and update operations to methods and expected status codes.",
        "Design a library loan API with sample requests, error responses and a retry-safe update.",
    ),
    "machine-learning": (
        ("python", "statistics"),
        "Training, validation and test sets",
        "Split a sample dataset on paper and identify which rows can be used for preprocessing.",
        "Design a classification experiment with a baseline, a held-out test set and a precision metric.",
    ),
    "statistics": (
        (),
        "Distributions and sampling",
        "Compare mean and median for a small dataset before and after adding an outlier.",
        "Write a short summary of a sample survey including uncertainty and sampling bias.",
    ),
    "django": (
        ("python",),
        "URL routing and views",
        "Trace a request from a URL pattern through a view to its response.",
        "Sketch a reading list with a book model, a list view and a detail route.",
    ),
    "postgresql": (
        ("sql",),
        "Constraints and indexes",
        "Design a table with a primary key and a foreign key. Identify a query that could use an index.",
        "Draft a library database schema and a query for overdue loans.",
    ),
    "javascript": (
        (),
        "Functions and array operations",
        "Use map and filter to transform a list of sample orders and select pending items.",
        "Create an order summary that groups the pending items by customer.",
    ),
    "html": (
        (),
        "Semantics and form labels",
        "Outline a page using headings, landmarks and a labeled form.",
        "Draft a registration page and check the order of its keyboard controls.",
    ),
    "css": (
        ("html",),
        "Layout and responsive sizing",
        "Compare grid and flex layouts for three cards at narrow and wide widths.",
        "Create a responsive card layout and check it at phone and desktop widths.",
    ),
    "react": (
        ("javascript", "html"),
        "Components, props and state",
        "Identify which component should own the state for a filtered list.",
        "Build a small searchable reading list with a controlled search field.",
    ),
    "typescript": (
        ("javascript",),
        "Types and narrowing",
        "Model a request as a union of loading, success and error states.",
        "Type a small search form and render each request state explicitly.",
    ),
    "pandas": (
        ("python",),
        "Data frames and grouped summaries",
        "Inspect a sample table for missing values and group records by category.",
        "Create a small data quality report with counts and a grouped summary.",
    ),
    "scikit-learn": (
        ("machine-learning",),
        "Pipelines and model evaluation",
        "Outline a preprocessing pipeline fitted on the training split only.",
        "Compare a dummy classifier and a simple model using the same validation split.",
    ),
}
