import sys
import random


#rows, columns, and total size
gridsize = [0, 0, 0]
celladjacent = []
cellneighbors = []

maxattempts = 200
maxremovals = 10
# Gives up on checking a board if it takes more steps than this per cell, the board is
# then treated as not having a unique solution
maxnodespercell = 10


def printhelp():
    print("Usage: ", sys.argv[0], " [options]")
    print("Generates tents and trees boards with a unique solution")
    print("Each board is printed on its own line as space-separated numbers:")
    print("the row and column counts, then each cell of the board (0 for empty,")
    print("1 for a tree), then the amount of tents in each row and then in each column")
    print("")
    print("-h --help             Print this message")
    print("--rows <n>            Number of rows in the board (default 8)")
    print("--cols <n>            Number of columns in the board (default 8)")
    print("--trees <n>           Minimum amount of trees (default about 1/5 of the cells)")
    print("--count <n>           Amount of boards to generate (default 1)")
    print("--solve               Output the solution after the board on the same line")
    print("                      (the board again, with 2 for each tent)")

    return 0

def setneighbors():
    global gridsize
    global celladjacent
    global cellneighbors

    celladjacent.clear()
    cellneighbors.clear()
    for cell in range(gridsize[2]):
        celladjacent.append(getcelladjacent(cell))
        cellneighbors.append(getcellneighbors(cell))

def getcellrow(cell: int):
    global gridsize

    return cell//(gridsize[1])

def getcellcol(cell: int):
    global gridsize

    return cell%(gridsize[1])

# Cells touching in any direction, including diagonals
def getcellneighbors(cell: int):
    global gridsize

    res = []
    cellrow = getcellrow(cell)
    cellcol = getcellcol(cell)

    for r in range(max(0, cellrow - 1), min(gridsize[0], cellrow + 2)):
        for c in range(max(0, cellcol - 1), min(gridsize[1], cellcol + 2)):
            neighbor = r * gridsize[1] + c
            if neighbor != cell:
                res.append(neighbor)

    return res

# Cells sharing an edge, a tent has to be next to its tree in one of these
def getcelladjacent(cell: int):
    global gridsize

    res = []
    cellrow = getcellrow(cell)
    cellcol = getcellcol(cell)

    if cellrow > 0:
        res.append(cell - gridsize[1])
    if cellrow < gridsize[0] - 1:
        res.append(cell + gridsize[1])
    if cellcol > 0:
        res.append(cell - 1)
    if cellcol < gridsize[1] - 1:
        res.append(cell + 1)

    return res

# Checks that every tent can be given its own tree next to it
def tentsmatchtrees(tents: list, istree: list):
    global celladjacent

    owner = {}

    def assign(tent, seen):
        for adj in celladjacent[tent]:
            if istree[adj] and adj not in seen:
                seen.add(adj)
                if adj not in owner or assign(owner[adj], seen):
                    owner[adj] = tent
                    return True

        return False

    for tent in tents:
        if not assign(tent, set()):
            return False

    return True

# Counts the ways to place tents on a board, stopping after limit solutions
# Fills in everything that is forced, then tries both options for some cell
# Gives up after maxnodes steps if it is nonzero
# Returns (amount of solutions found, first solution found as a list of tent cells or None,
# whether it gave up)
def searchtents(istree: list, rowcounts: list, colcounts: list, limit: int, maxnodes: int = 0):
    global gridsize
    global celladjacent
    global cellneighbors

    rows = gridsize[0]
    cols = gridsize[1]
    size = gridsize[2]

    treecells = [cell for cell in range(size) if istree[cell]]
    if sum(rowcounts) != len(treecells) or sum(colcounts) != len(treecells):
        return (0, None, False)

    # Lines are the rows followed by the columns
    linecells = [[r * cols + c for c in range(cols)] for r in range(rows)]
    linecells += [[r * cols + c for r in range(rows)] for c in range(cols)]
    linecounts = rowcounts + colcounts

    # 0 is undecided, 1 is a tree, 2 is a tent and 3 is no tent
    # Tents can only be in empty cells next to a tree
    cells = [1 if istree[cell] else 3 for cell in range(size)]
    for cell in range(size):
        if not istree[cell] and any(istree[adj] for adj in celladjacent[cell]):
            cells[cell] = 0

    trail = []
    state = {"count": 0, "solution": None, "nodes": 0, "aborted": False}

    def setcell(cell, value):
        trail.append((cell, cells[cell]))
        cells[cell] = value

    # Returns False if the board can't be completed
    def settent(cell):
        if cells[cell] == 2:
            return True
        if cells[cell] != 0:
            return False

        setcell(cell, 2)
        for neighbor in cellneighbors[cell]:
            if cells[neighbor] == 2:
                return False
            if cells[neighbor] == 0:
                setcell(neighbor, 3)

        return True

    def propagate():
        changed = True
        while changed:
            changed = False

            for line in range(rows + cols):
                placed = 0
                undecided = []
                capacity = 0
                run = 0
                for cell in linecells[line]:
                    if cells[cell] == 2:
                        placed += 1
                    if cells[cell] == 0:
                        undecided.append(cell)
                        run += 1
                    else:
                        capacity += (run + 1) // 2
                        run = 0
                capacity += (run + 1) // 2

                needed = linecounts[line] - placed
                if needed < 0 or needed > capacity:
                    return False

                if undecided and needed == 0:
                    for cell in undecided:
                        setcell(cell, 3)
                    changed = True
                elif undecided and needed == len(undecided):
                    for cell in undecided:
                        if not settent(cell):
                            return False
                    changed = True

            for tree in treecells:
                options = [adj for adj in celladjacent[tree] if cells[adj] == 0 or cells[adj] == 2]
                if not options:
                    return False

                if len(options) == 1 and cells[options[0]] == 0:
                    if not settent(options[0]):
                        return False
                    changed = True

        return True

    def search():
        if state["count"] >= limit or state["aborted"]:
            return

        state["nodes"] += 1
        if maxnodes and state["nodes"] > maxnodes:
            state["aborted"] = True
            return

        mark = len(trail)

        if propagate():
            # Try both options for a cell next to the tree with the fewest options
            best = -1
            bestcount = 10
            for tree in treecells:
                options = [adj for adj in celladjacent[tree] if cells[adj] == 0 or cells[adj] == 2]
                undecided = [adj for adj in options if cells[adj] == 0]
                if undecided and len(options) < bestcount:
                    best = undecided[0]
                    bestcount = len(options)

            if best == -1:
                tents = [cell for cell in range(size) if cells[cell] == 2]
                if tentsmatchtrees(tents, istree):
                    state["count"] += 1
                    if state["solution"] is None:
                        state["solution"] = tents
            else:
                inner = len(trail)
                if settent(best):
                    search()
                while len(trail) > inner:
                    (cell, old) = trail.pop()
                    cells[cell] = old

                if state["count"] < limit and not state["aborted"]:
                    setcell(best, 3)
                    search()

        while len(trail) > mark:
            (cell, old) = trail.pop()
            cells[cell] = old

    search()

    return (state["count"], state["solution"], state["aborted"])

# Returns the board of a list of (tent, tree) pairs: 1 for trees, and the tent counts
def getboard(pairs: list):
    global gridsize

    istree = [False] * gridsize[2]
    rowcounts = [0] * gridsize[0]
    colcounts = [0] * gridsize[1]

    for (tent, tree) in pairs:
        istree[tree] = True
        rowcounts[getcellrow(tent)] += 1
        colcounts[getcellcol(tent)] += 1

    return (istree, rowcounts, colcounts)

# Whether the board has exactly one solution, which has to be proven within the step limit
def isunique(pairs: list):
    global gridsize

    (istree, rowcounts, colcounts) = getboard(pairs)
    (count, _, aborted) = searchtents(istree, rowcounts, colcounts, 2, maxnodespercell * gridsize[2] + 200)

    return count == 1 and not aborted

# Adds a tent somewhere it doesn't touch another tent, along with a tree next to it
# Returns False if there is nowhere to add one
def addrandompair(pairs: list):
    global gridsize
    global celladjacent
    global cellneighbors

    taken = [False] * gridsize[2]
    blocked = [False] * gridsize[2]
    for (tent, tree) in pairs:
        taken[tent] = True
        taken[tree] = True
        blocked[tent] = True
        for neighbor in cellneighbors[tent]:
            blocked[neighbor] = True

    options = []
    for cell in range(gridsize[2]):
        if taken[cell] or blocked[cell]:
            continue

        if any(not taken[adj] for adj in celladjacent[cell]):
            options.append(cell)

    if not options:
        return False

    tent = random.choice(options)
    tree = random.choice([adj for adj in celladjacent[tent] if not taken[adj]])
    pairs.append((tent, tree))

    return True

# Creates a random board and keeps adding trees and tents until the solution is unique
# Returns a list of (tent, tree) pairs, or None if it ran out of space
def generatepairs(target: int):
    pairs = []

    while len(pairs) < target:
        if not addrandompair(pairs):
            return None

    while not isunique(pairs):
        if not addrandompair(pairs):
            return None

    return pairs

# Removes trees along with their tents in random order, keeping only removals that
# leave exactly one solution
# Stops once only target trees remain, or when nothing else can be removed
def removepairs(pairs: list, target: int):
    pairs = pairs.copy()
    random.shuffle(pairs)

    for pair in pairs.copy():
        if len(pairs) <= target:
            break

        pairs.remove(pair)

        if not isunique(pairs):
            pairs.append(pair)

    return pairs

# Returns (board, rowcounts, colcounts, solution), or None if no board could be made
def generateboard(target: int):
    global gridsize

    best = None
    removals = 0

    for attempt in range(maxattempts):
        pairs = generatepairs(target)
        if pairs is None:
            continue

        pairs = removepairs(pairs, target)
        removals += 1

        if best is None or len(pairs) < len(best):
            best = pairs

        if len(best) <= target or removals >= maxremovals:
            break

    if best is None:
        return None

    (istree, rowcounts, colcounts) = getboard(best)

    board = [1 if istree[cell] else 0 for cell in range(gridsize[2])]
    solution = board.copy()
    for (tent, tree) in best:
        solution[tent] = 2

    return (board, rowcounts, colcounts, solution)

def getboardstr(board: list, rowcounts: list, colcounts: list):
    global gridsize

    s = f"{gridsize[0]} {gridsize[1]}"
    for cell in board:
        s = s + " " + str(cell)
    for count in rowcounts:
        s = s + " " + str(count)
    for count in colcounts:
        s = s + " " + str(count)

    return s


def main():
    global gridsize

    args = sys.argv[1:]

    rows = 8
    cols = 8
    trees = -1
    count = 1
    outputsolution = False

    skipnext = False

    for i in range(0, len(args)):
        if skipnext:
            skipnext = False
            continue
        arg = args[i]

        if arg == "-h" or arg == "--help":
            printhelp()
            return 0
        elif arg == "--solve":
            outputsolution = True
        elif arg in ("--rows", "--cols", "--trees", "--count"):
            if i + 1 >= len(args) or not args[i + 1].isdigit():
                print("Invalid syntax:", arg, "requires a non-negative number")
                return 1

            value = int(args[i + 1])
            if arg == "--rows":
                rows = value
            elif arg == "--cols":
                cols = value
            elif arg == "--trees":
                trees = value
            else:
                count = value
            skipnext = True
        else:
            print("Invalid syntax: unknown argument", arg)
            return 1

    if rows <= 0 or cols <= 0:
        print("Invalid syntax: --rows and --cols must be positive")
        return 1

    gridsize[0] = rows
    gridsize[1] = cols
    gridsize[2] = rows * cols
    setneighbors()

    if trees == -1:
        trees = max(1, round(gridsize[2] * 0.2))
    elif trees > (rows + 1) // 2 * ((cols + 1) // 2):
        print("Invalid syntax: --trees can't be more than", (rows + 1) // 2 * ((cols + 1) // 2),
                "for this board size")
        return 1

    sys.setrecursionlimit(max(1000, gridsize[2] * 2 + 100))

    for i in range(count):
        board = generateboard(trees)

        if board is None:
            print("Failed to generate a board", file=sys.stderr)
            return 1

        (cells, rowcounts, colcounts, solution) = board

        line = getboardstr(cells, rowcounts, colcounts)
        if outputsolution:
            line = line + " " + " ".join(str(cell) for cell in solution)

        print(line)

    return 0


if __name__ == "__main__":
    main()