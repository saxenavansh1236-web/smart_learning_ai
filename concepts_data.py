"""Concept (sub-topic) of every built-in question, so weak areas are found per concept, not per subject.

Each rule is (text found in the question, concept name). Matching is case-insensitive; first match wins.
"""
CONCEPT_RULES = {
    "Python Basics": [
        ("define a function", "Functions"), ("type(5)", "Data types"), ("len(", "Lists"),
        ("immutable", "Data types"), ("'ab'", "Strings"), ("x*x", "Loops"),
        ("comments", "Syntax"), ("variable name", "Variables"), ("range(1, 4)", "Loops"),
        ("end of a list", "Lists"), ("10 // 3", "Operators"), ("'is' operator", "Operators"),
    ],
    "Arrays": [
        ("indexing starts", "Indexing"), ("first element", "Indexing"), ("accessing an array element", "Complexity"),
        ("a[-1]", "Indexing"), ("binary search", "Searching"), ("inserting an element", "Insertion and deletion"),
        ("stores its elements", "Memory layout"), ("0-based", "Indexing"), ("fastest on an unsorted", "Complexity"),
        ("linear search", "Searching"), ("pair with a given sum", "Two pointers"), ("deleting an element", "Insertion and deletion"),
    ],
    "Recursion": [
        ("must have a", "Base case"), ("recursion means", "Recursion basics"), ("factorial(4)", "Factorial"),
        ("no base case", "Base case"), ("fib(6)", "Fibonacci"), ("fibonacci", "Fibonacci"),
        ("commonly solved", "Recursion basics"), ("stored in the", "Call stack"), ("base case of", "Base case"),
        ("sum(4)", "Tracing recursion"), ("space complexity", "Call stack"), ("two recursive calls", "Classic problems"),
    ],
    "SQL": [
        ("retrieve data", "SELECT queries"), ("filter rows", "Filtering"), ("sort the result", "Sorting"),
        ("count(*)", "Aggregate functions"), ("join", "Joins"), ("having clause", "Grouping"),
        ("add new rows", "Data modification"), ("duplicate values", "SELECT queries"), ("average value", "Aggregate functions"),
        ("uniquely identifies", "Keys"), ("where and having", "Grouping"), ("foreign key", "Keys"),
    ],
}


def concept_for(topic, question):
    """Return the concept of a built-in question, or None if no rule matches."""
    text = (question or "").lower()
    for needle, concept in CONCEPT_RULES.get(topic, []):
        if needle in text:
            return concept
    return None
