def starPattern(n):
    """Print a right triangle of n rows of "* " and return None.

    Row i holds i stars, so n=3 prints three lines: "* ", "* * ", "* * * ".

    Empty case: for n < 1 (0, -3, ...) the outer range(1, n+1) is empty, so
    the function prints nothing and returns None. It does not raise, and it
    stays usable for later calls. Only integers are supported; a float or
    string fails inside range() with Python's own TypeError.
    """
    for i in range(1, n+1):
        for j in range(1, i+1):
            print("* ", end="")
        print()


n = int(input("Enter the number of rows: "))
starPattern(n)
