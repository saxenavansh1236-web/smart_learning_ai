# Question bank. Format:
# (topic, difficulty, question, CORRECT answer, wrong1, wrong2, wrong3)
# The correct answer is written first here for convenience;
# database.py shuffles the options when saving so the answer is not always "A".

QUESTIONS = [
    # ---------- Python Basics ----------
    ("Python Basics", "easy", "Which keyword is used to define a function in Python?", "def", "func", "function", "define"),
    ("Python Basics", "easy", "What is the output of print(type(5))?", "<class 'int'>", "<class 'str'>", "<class 'float'>", "<class 'num'>"),
    ("Python Basics", "medium", "What does len([1, 2, 3]) return?", "3", "2", "4", "Error"),
    ("Python Basics", "medium", "Which of these data types is immutable?", "tuple", "list", "dict", "set"),
    ("Python Basics", "hard", "What is the output of print(3 * 'ab' + 'c')?", "abababc", "ababc", "ab3c", "Error"),
    ("Python Basics", "hard", "What does [x*x for x in range(3)] produce?", "[0, 1, 4]", "[1, 4, 9]", "[0, 1, 2]", "[0, 2, 4]"),

    # ---------- Arrays ----------
    ("Arrays", "easy", "In most programming languages, array indexing starts from?", "0", "1", "-1", "2"),
    ("Arrays", "easy", "Which expression gives the first element of list a in Python?", "a[0]", "a[1]", "a(0)", "a.first()"),
    ("Arrays", "medium", "What is the time complexity of accessing an array element by index?", "O(1)", "O(n)", "O(log n)", "O(n^2)"),
    ("Arrays", "medium", "What does a[-1] return in Python?", "The last element", "The first element", "An error", "None"),
    ("Arrays", "hard", "What is the time complexity of binary search on a sorted array?", "O(log n)", "O(n)", "O(n log n)", "O(1)"),
    ("Arrays", "hard", "Inserting an element at the beginning of an array of n elements takes?", "O(n)", "O(1)", "O(log n)", "O(n^2)"),

    # ---------- Recursion ----------
    ("Recursion", "easy", "Every recursive function must have a:", "Base case", "Loop", "Array", "Class"),
    ("Recursion", "easy", "Recursion means a function that:", "Calls itself", "Calls another function only", "Never returns", "Has no parameters"),
    ("Recursion", "medium", "What does factorial(4) return when written recursively?", "24", "10", "12", "16"),
    ("Recursion", "medium", "What happens if a recursive function has no base case?", "Stack overflow / RecursionError", "It returns 0", "It prints nothing", "It runs faster"),
    ("Recursion", "hard", "If fib(0)=0, fib(1)=1 and fib(n)=fib(n-1)+fib(n-2), what is fib(6)?", "8", "13", "5", "21"),
    ("Recursion", "hard", "What is the time complexity of naive recursive Fibonacci?", "O(2^n)", "O(n)", "O(log n)", "O(n^2)"),

    # ---------- SQL ----------
    ("SQL", "easy", "Which SQL command is used to retrieve data?", "SELECT", "GET", "FETCH", "OPEN"),
    ("SQL", "easy", "Which clause is used to filter rows?", "WHERE", "ORDER BY", "GROUP BY", "LIMIT"),
    ("SQL", "medium", "Which clause is used to sort the result?", "ORDER BY", "SORT", "GROUP BY", "ARRANGE"),
    ("SQL", "medium", "What does COUNT(*) return?", "Number of rows", "Sum of values", "Average value", "Maximum value"),
    ("SQL", "hard", "Which JOIN returns all rows from the left table plus matching rows from the right?", "LEFT JOIN", "INNER JOIN", "CROSS JOIN", "SELF JOIN"),
    ("SQL", "hard", "The HAVING clause is used to:", "Filter groups after GROUP BY", "Filter rows before grouping", "Sort the result", "Insert data"),

    # ---------- Extra questions (so every built-in topic has 12) ----------
    ("Python Basics", "easy", "Which symbol is used for single-line comments in Python?", "#", "//", "/* */", "--"),
    ("Python Basics", "easy", "Which of these is a valid variable name in Python?", "my_var", "2var", "my-var", "my var"),
    ("Python Basics", "medium", "What does range(1, 4) produce?", "1, 2, 3", "1, 2, 3, 4", "0, 1, 2, 3", "2, 3, 4"),
    ("Python Basics", "medium", "Which method adds an element to the end of a list?", "append()", "add()", "insert_end()", "push()"),
    ("Python Basics", "hard", "What is the output of print(10 // 3)?", "3", "3.33", "4", "1"),
    ("Python Basics", "hard", "What does the 'is' operator check?", "Whether two names refer to the same object", "Whether two values are equal", "Whether a value is a string", "Whether a value is None only"),

    ("Arrays", "easy", "An array stores its elements in:", "Contiguous memory locations", "Random memory locations", "A linked chain", "Only on the hard disk"),
    ("Arrays", "easy", "In a 0-based array of size n, the index of the last element is:", "n-1", "n", "n+1", "1"),
    ("Arrays", "medium", "Which operation is fastest on an unsorted array?", "Accessing an element by index", "Searching for a value", "Inserting at the start", "Deleting from the middle"),
    ("Arrays", "medium", "What is the time complexity of linear search?", "O(n)", "O(1)", "O(log n)", "O(n^2)"),
    ("Arrays", "hard", "Which technique finds a pair with a given sum in a sorted array in O(n)?", "Two-pointer technique", "Selection sort", "Binary tree traversal", "Matrix multiplication"),
    ("Arrays", "hard", "Deleting an element from the middle of an array requires:", "Shifting the following elements", "Nothing, it is O(1)", "Rebuilding all memory", "Sorting the array"),

    ("Recursion", "easy", "Which problem is commonly solved using recursion?", "Factorial of a number", "Printing a fixed string once", "Adding two numbers", "Declaring a variable"),
    ("Recursion", "easy", "Recursive function calls are stored in the:", "Call stack", "Queue", "Hash table", "Database"),
    ("Recursion", "medium", "What is the base case of a recursive factorial(n)?", "n == 0 returns 1", "n == 1 returns 0", "n == 10 returns 10", "There is no base case"),
    ("Recursion", "medium", "If sum(n) = n + sum(n-1) and sum(0) = 0, what is sum(4)?", "10", "4", "6", "24"),
    ("Recursion", "hard", "What is the space complexity of recursive factorial(n) because of the call stack?", "O(n)", "O(1)", "O(log n)", "O(n^2)"),
    ("Recursion", "hard", "Which classic problem makes two recursive calls at each step?", "Tower of Hanoi", "Linear search", "Printing 1 to n with a loop", "Finding an array length"),

    ("SQL", "easy", "Which command is used to add new rows to a table?", "INSERT", "ADD ROW", "APPEND", "PUT"),
    ("SQL", "easy", "Which keyword removes duplicate values from a SELECT result?", "DISTINCT", "UNIQUE ROWS", "REMOVE", "SINGLE"),
    ("SQL", "medium", "Which aggregate function returns the average value?", "AVG()", "MEAN()", "AVERAGE()", "MID()"),
    ("SQL", "medium", "Which constraint uniquely identifies each row in a table?", "PRIMARY KEY", "FOREIGN KEY", "CHECK", "DEFAULT"),
    ("SQL", "hard", "What is the difference between WHERE and HAVING?", "WHERE filters rows, HAVING filters groups", "WHERE filters groups, HAVING filters rows", "They are identical", "HAVING works only with INSERT"),
    ("SQL", "hard", "A FOREIGN KEY is used to:", "Link a column to the primary key of another table", "Sort the table", "Encrypt the column", "Count the rows"),
]
