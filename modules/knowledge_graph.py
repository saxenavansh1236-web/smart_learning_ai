"""Knowledge graph: which concept must be understood before which (prerequisites).

Example: Loops needs Operators and Lists; Base case needs Recursion basics; Recursion basics needs Functions.
The graph covers the built-in concepts. It is used to (1) show a concept map, (2) find the ROOT CAUSE of a weak
concept (a weak prerequisite), and (3) suggest what to learn next (concepts whose prerequisites are mastered).
"""
from concepts_data import CONCEPT_RULES
from modules.gap_detection import topic_accuracy

PREREQS = {
    # Python Basics
    "Syntax": [], "Variables": ["Syntax"], "Data types": ["Variables"], "Operators": ["Data types"],
    "Strings": ["Data types"], "Lists": ["Data types"], "Loops": ["Operators", "Lists"],
    "Functions": ["Variables", "Operators"],
    # Arrays
    "Memory layout": [], "Indexing": ["Memory layout"], "Complexity": ["Indexing"],
    "Searching": ["Indexing", "Complexity"], "Insertion and deletion": ["Indexing", "Complexity"],
    "Two pointers": ["Searching", "Loops"],
    # Recursion
    "Recursion basics": ["Functions"], "Base case": ["Recursion basics"], "Call stack": ["Recursion basics"],
    "Factorial": ["Base case"], "Fibonacci": ["Base case"], "Tracing recursion": ["Call stack", "Base case"],
    "Classic problems": ["Tracing recursion", "Fibonacci"],
    # SQL
    "SELECT queries": [], "Filtering": ["SELECT queries"], "Sorting": ["SELECT queries"],
    "Aggregate functions": ["SELECT queries"], "Grouping": ["Aggregate functions", "Filtering"],
    "Keys": ["SELECT queries"], "Joins": ["Keys"], "Data modification": ["SELECT queries"],
}
TOPIC_OF = {concept: topic for topic, rules in CONCEPT_RULES.items() for _, concept in rules}
TOPIC_ORDER = list(CONCEPT_RULES.keys())
MASTERED_AT = 70            # a concept is mastered with 2+ attempts and at least this accuracy


def _stats(user_id):
    return {t["topic"]: t for t in topic_accuracy(user_id)}


def _is_mastered(stat):
    return bool(stat and stat["attempted"] >= 2 and stat["accuracy"] >= MASTERED_AT)


def _depths():
    memo = {}

    def depth(c):
        if c not in memo:
            pre = [p for p in PREREQS.get(c, []) if p in PREREQS]
            memo[c] = 0 if not pre else 1 + max(depth(p) for p in pre)
        return memo[c]
    return {c: depth(c) for c in PREREQS}


def graph_for_user(user_id):
    """All concepts with their state: mastered, learning, weak, ready (can start now) or locked (prerequisite missing)."""
    stats, depths, nodes = _stats(user_id), _depths(), []
    for concept, pre in PREREQS.items():
        s = stats.get(concept)
        blocking = [p for p in pre if not _is_mastered(stats.get(p))]
        if _is_mastered(s):
            state = "mastered"
        elif s:
            state = "weak" if s["status"] == "weak" else "learning"
        else:
            state = "ready" if not blocking else "locked"
        nodes.append({"concept": concept, "topic": TOPIC_OF.get(concept, ""), "prereqs": pre, "blocking": blocking,
                      "state": state, "accuracy": s["accuracy"] if s else None, "attempts": s["attempted"] if s else 0,
                      "depth": depths[concept]})
    return nodes


def grouped_levels(nodes):
    """{topic: [[level-0 nodes], [level-1 nodes], ...]} for drawing the map."""
    out = {}
    for topic in TOPIC_ORDER:
        mine = [n for n in nodes if n["topic"] == topic]
        top = max((n["depth"] for n in mine), default=-1)
        out[topic] = [[n for n in mine if n["depth"] == lv] for lv in range(top + 1)]
    return out


def root_causes(user_id, concept):
    """Prerequisites of a weak concept that are not mastered yet (the likely ROOT CAUSE), earliest basics first."""
    stats, seen, found = _stats(user_id), set(), []

    def visit(c, depth):
        for p in PREREQS.get(c, []):
            if p in seen:
                continue
            seen.add(p)
            s = stats.get(p)
            if not _is_mastered(s):
                found.append({"concept": p, "topic": TOPIC_OF.get(p, ""), "accuracy": s["accuracy"] if s else None,
                              "attempts": s["attempted"] if s else 0,
                              "reason": f"{s['accuracy']:.0f}% accuracy in {s['attempted']} attempt(s)" if s else "not practised yet"})
            if depth < 2:
                visit(p, depth + 1)
    visit(concept, 0)
    return list(reversed(found))[:4]


def next_concepts(user_id, limit=4):
    """Concepts the student can start now: never practised and every prerequisite mastered."""
    return [n for n in graph_for_user(user_id) if n["state"] == "ready"][:limit]