import sys
import random


#rows, columns, and total size
gridsize = [0, 0, 0]
celladjacent = []

maxlayouts = 200
maxrepairs = 300


def printhelp():
    print("Usage: ", sys.argv[0], " [options]")
    print("Generates queens boards with a unique solution")
    print("Each board is printed on its own line as space-separated numbers:")
    print("the size of the board, then the region number (1, 2, ...) of each cell")
    print("")
    print("-h --help             Print this message")
    print("--size <n>            Number of rows and columns in the board (default 8)")
    print("--count <n>           Amount of boards to generate (default 1)")
    print("--solve               Output the solution after the board on the same line")
    print("                      (a 1 for each cell with a queen and a 0 for the others)")

    return 0

def setadjacent():
    global gridsize
    global celladjacent

    celladjacent.clear()
    for cell in range(gridsize[2]):
        celladjacent.append(getcelladjacent(cell))

# Cells sharing an edge, used for keeping regions connected
def getcelladjacent(cell: int):
    global gridsize

    res = []
    cellrow = cell//(gridsize[1])
    cellcol = cell%(gridsize[1])

    if cellrow > 0:
        res.append(cell - gridsize[1])
    if cellrow < gridsize[0] - 1:
        res.append(cell + gridsize[1])
    if cellcol > 0:
        res.append(cell - 1)
    if cellcol < gridsize[1] - 1:
        res.append(cell + 1)

    return res

# Places a queen in each row, in different columns and without touching each other
# Returns the column of the queen in each row, or None if there is no way to
def generatequeens():
    global gridsize

    size = gridsize[0]
    queens = []
    used = [False] * size

    def place(row):
        if row == size:
            return True

        cols = list(range(size))
        random.shuffle(cols)
        for col in cols:
            if used[col] or (queens and abs(queens[-1] - col) < 2):
                continue

            used[col] = True
            queens.append(col)

            if place(row + 1):
                return True

            queens.pop()
            used[col] = False

        return False

    if not place(0):
        return None

    return queens

# Grows a region from each queen until the whole board is covered
# Returns the region of each cell, numbered from 0
def generateregions(queens: list):
    global gridsize
    global celladjacent

    size = gridsize[0]
    regions = [-1] * gridsize[2]
    for row in range(size):
        regions[row * size + queens[row]] = row

    unassigned = [cell for cell in range(gridsize[2]) if regions[cell] == -1]

    while unassigned:
        # Cells next to a region that doesn't have one yet
        frontier = [cell for cell in unassigned if any(regions[adj] != -1 for adj in celladjacent[cell])]

        cell = random.choice(frontier)
        regions[cell] = random.choice([regions[adj] for adj in celladjacent[cell] if regions[adj] != -1])
        unassigned.remove(cell)

    return regions

# Finds ways to place the queens on a board, stopping after limit solutions
# Every row, column and region needs a queen, so the search always picks the one with the
# fewest cells left and tries a queen in each of them
# Returns the solutions, each as a sorted list of queen cells
def searchqueens(regions: list, limit: int):
    global gridsize

    size = gridsize[0]
    cellcount = gridsize[2]

    # Sets of cells are stored as bits of a number
    units = [0] * (size * 3)
    for cell in range(cellcount):
        units[cell // size] |= 1 << cell
        units[size + cell % size] |= 1 << cell
        units[size * 2 + regions[cell]] |= 1 << cell

    # The cells a queen in a cell takes away: the units it is in and the cells around it
    attacks = [0] * cellcount
    for cell in range(cellcount):
        mask = units[cell // size] | units[size + cell % size] | units[size * 2 + regions[cell]]
        for r in range(max(0, cell // size - 1), min(size, cell // size + 2)):
            for c in range(max(0, cell % size - 1), min(size, cell % size + 2)):
                mask |= 1 << (r * size + c)
        attacks[cell] = mask

    solutions = []
    queens = []

    def place(available, satisfied):
        if len(solutions) >= limit:
            return

        if len(queens) == size:
            solutions.append(sorted(queens))
            return

        best = -1
        bestmask = 0
        bestcount = cellcount + 1
        for unit in range(size * 3):
            if (satisfied >> unit) & 1:
                continue

            mask = available & units[unit]
            count = bin(mask).count("1")
            if count < bestcount:
                best = unit
                bestmask = mask
                bestcount = count
                if count <= 1:
                    break

        if bestcount == 0:
            return

        while bestmask:
            low = bestmask & -bestmask
            bestmask ^= low
            cell = low.bit_length() - 1

            queens.append(cell)
            place(available & ~attacks[cell],
                  satisfied | (1 << (cell // size)) | (1 << (size + cell % size)) | (1 << (size * 2 + regions[cell])))
            queens.pop()

            if len(solutions) >= limit:
                return

    place((1 << cellcount) - 1, 0)

    return solutions

# Whether the cells of a region are still connected without a cell of it
def staysconnected(regions: list, region: int, removed: int):
    global celladjacent

    cells = [cell for cell in range(gridsize[2]) if regions[cell] == region and cell != removed]

    seen = {cells[0]}
    todo = [cells[0]]
    while todo:
        cell = todo.pop()
        for adj in celladjacent[cell]:
            if regions[adj] == region and adj != removed and adj not in seen:
                seen.add(adj)
                todo.append(adj)

    return len(seen) == len(cells)

# Moves a cell to a next-door region, as long as its old region stays connected
# Returns the possible moves of a cell as a list of (cell, new region)
def getmoves(regions: list, cell: int):
    global celladjacent

    moves = []
    for adj in celladjacent[cell]:
        if regions[adj] != regions[cell] and (cell, regions[adj]) not in moves \
                and staysconnected(regions, regions[cell], cell):
            moves.append((cell, regions[adj]))

    return moves

# Changes the regions until only the queens in the starting solution fit
# Each time other solutions are found, a cell of one of them is moved to a next-door region,
# which means that solution has two queens in a region and none in another
# Returns whether the board has a unique solution in the end
def makeunique(regions: list, queens: list):
    global gridsize

    for attempt in range(maxrepairs):
        solutions = searchqueens(regions, 8)

        if len(solutions) == 1:
            return True

        moves = []
        for solution in solutions:
            if solution != queens:
                for cell in solution:
                    if cell not in queens:
                        moves += getmoves(regions, cell)

        # If none of those can move, change some other cell so the board is different
        if not moves:
            for cell in range(gridsize[2]):
                if cell not in queens:
                    moves += getmoves(regions, cell)

        if not moves:
            return False

        (cell, region) = random.choice(moves)
        regions[cell] = region

    return False

# Returns (regions, solution as a list of queen cells), or None if no board could be made
def generateboard():
    global gridsize

    for attempt in range(maxlayouts):
        cols = generatequeens()
        if cols is None:
            return None

        regions = generateregions(cols)
        queens = [row * gridsize[0] + cols[row] for row in range(gridsize[0])]

        if makeunique(regions, queens):
            # Number the regions in reading order
            renumber = {}
            for cell in range(gridsize[2]):
                if regions[cell] not in renumber:
                    renumber[regions[cell]] = len(renumber)
                regions[cell] = renumber[regions[cell]]

            return (regions, queens)

    return None

def getboardstr(regions: list):
    global gridsize

    s = f"{gridsize[0]}"
    for region in regions:
        s = s + " " + str(region + 1)

    return s

if __name__ == "__main__":
    def main():
        global gridsize

        args = sys.argv[1:]

        size = 8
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
            elif arg in ("--size", "--count"):
                if i + 1 >= len(args) or not args[i + 1].isdigit():
                    print("Invalid syntax:", arg, "requires a non-negative number")
                    return 1

                value = int(args[i + 1])
                if arg == "--size":
                    size = value
                else:
                    count = value
                skipnext = True
            else:
                print("Invalid syntax: unknown argument", arg)
                return 1

        if size <= 0:
            print("Invalid syntax: --size must be positive")
            return 1
        if size == 2 or size == 3:
            print("Invalid syntax: queens can't be placed on a board of size", size)
            return 1

        gridsize[0] = size
        gridsize[1] = size
        gridsize[2] = size * size
        setadjacent()

        sys.setrecursionlimit(max(1000, gridsize[2] * 2 + 100))

        for i in range(count):
            board = generateboard()

            if board is None:
                print("Failed to generate a board", file=sys.stderr)
                return 1

            (regions, queens) = board

            line = getboardstr(regions)
            if outputsolution:
                solution = [0] * gridsize[2]
                for cell in queens:
                    solution[cell] = 1
                line = line + " " + " ".join(str(cell) for cell in solution)

            print(line)

        return 0


if __name__ == "__main__":
    sys.exit(main())