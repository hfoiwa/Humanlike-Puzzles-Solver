import sys
import random


#rows, columns, and total size (a K-doku board is always square)
gridsize = [0, 0, 0]
cellgroups = []
groupcells = []
groupops = []
grouptargets = []
grouptuples = []
# Remembers the tuples of regions already seen, repairing a board only changes a few regions
tuplecache = {}

# a = add, s = subtract, m = multiply, d = divide
allops = "asmd"
opsymbols = {"a": "+", "s": "-", "m": "x", "d": "/"}

minregionsize = 2
maxregionsize = 4
maxlayouts = 5
# Search steps allowed for one uniqueness check, if it takes more another cell is given
maxnodes = 1500


def printhelp():
    print("Usage: ", sys.argv[0], " [options]")
    print("Generates K-doku boards with a unique solution")
    print("Each board is printed on its own line as space-separated values:")
    print("the board size, the region number (1, 2, ...) of each cell,")
    print("then the clue of each region (a target number and an operation + - x / =)")
    print("")
    print("-h --help             Print this message")
    print("--size <n>            Side length of the board, 1 to 9 (default 6)")
    print("--count <n>           Amount of boards to generate (default 1)")
    print("--maxregion <n>       Maximum amount of cells in a region (default 4)")
    print("--tries <n>           Layouts to try per board, more tries can give fewer given digits (default 5)")
    print("--allow <opstr>       Only use these operations")
    print("--disallow <opstr>    Don't use these operations")
    print("--solve               Output the solution after the board on the same line")
    print("")
    print("An opstr is made of the letters a (add), s (subtract), m (multiply), d (divide)")
    print("Subtraction and division are only used in regions of two cells")
    print("Regions of one cell are given as the digit itself, like 3=")

    return 0

def setregions(regions: list, ops: list, targets: list):
    global cellgroups
    global groupcells
    global groupops
    global grouptargets
    global grouptuples

    cellgroups.clear()
    groupcells.clear()
    for i in range(len(regions)):
        cellgroups.append(regions[i])
        while len(groupcells) <= regions[i]:
            groupcells.append([])
        groupcells[regions[i]].append(i)

    groupops.clear()
    groupops.extend(ops)
    grouptargets.clear()
    grouptargets.extend(targets)

    grouptuples.clear()
    for group in range(len(groupcells)):
        key = (tuple(groupcells[group]), groupops[group], grouptargets[group])
        if key not in tuplecache:
            tuplecache[key] = buildtuples(group)
        grouptuples.append(tuplecache[key])

def getcellrow(cell: int):
    global gridsize

    return cell//(gridsize[1])

def getcellcol(cell: int):
    global gridsize

    return cell%(gridsize[1])

# Cells sharing an edge, used for keeping regions connected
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

# Splits the board into connected regions of size 1 to maxregionsize
# Most regions end up between minregionsize and maxregionsize
# Returns the region of each cell, numbered from 0
def generateregions():
    global gridsize

    minsize = min(minregionsize, maxregionsize)
    size = gridsize[2]
    regions = [-1] * size
    regionsizes = []

    order = list(range(size))
    random.shuffle(order)

    for start in order:
        if regions[start] != -1:
            continue

        index = len(regionsizes)
        target = random.randint(minsize, maxregionsize)
        regions[start] = index
        regioncells = [start]

        while len(regioncells) < target:
            frontier = []
            for cell in regioncells:
                for adj in getcelladjacent(cell):
                    if regions[adj] == -1 and adj not in frontier:
                        frontier.append(adj)

            if not frontier:
                break

            chosen = random.choice(frontier)
            regions[chosen] = index
            regioncells.append(chosen)

        regionsizes.append(len(regioncells))

    # Merge small regions into a neighboring region where there is room
    merged = True
    while merged:
        merged = False

        for index in sorted(range(len(regionsizes)), key=lambda k: regionsizes[k]):
            if regionsizes[index] == 0 or regionsizes[index] >= minsize:
                continue

            cells = [cell for cell in range(size) if regions[cell] == index]
            options = []
            for cell in cells:
                for adj in getcelladjacent(cell):
                    other = regions[adj]
                    if other != index and regionsizes[other] + regionsizes[index] <= maxregionsize:
                        options.append(other)

            if options:
                target = random.choice(options)
                for cell in cells:
                    regions[cell] = target
                regionsizes[target] += regionsizes[index]
                regionsizes[index] = 0
                merged = True
                break

    # Renumber the regions in reading order
    renumber = {}
    for cell in range(size):
        if regions[cell] not in renumber:
            renumber[regions[cell]] = len(renumber)
        regions[cell] = renumber[regions[cell]]

    return regions

# Applies a region's operation to the digits of the region
# Returns None if the operation doesn't work for these digits
def evaluate(op: str, digs: list):
    if op == "+":
        return sum(digs)

    if op == "=":
        return digs[0] if len(digs) == 1 else None

    if op == "x":
        prod = 1
        for dig in digs:
            prod *= dig
        return prod

    rest = list(digs)
    top = max(rest)
    rest.remove(top)

    if op == "-":
        return top - sum(rest)

    if op == "/":
        prod = 1
        for dig in rest:
            prod *= dig
        if top % prod != 0:
            return None
        return top // prod

    return None

# All digit assignments for a region that give its target
# Cells of the region in the same row or column must differ
def buildtuples(group: int):
    global gridsize
    global groupcells
    global groupops
    global grouptargets

    cells = groupcells[group]
    op = groupops[group]
    target = grouptargets[group]
    size = gridsize[0]

    res = []
    cur = []

    def rec(i, acc):
        if i == len(cells):
            if evaluate(op, cur) == target:
                res.append(tuple(cur))
            return

        row = getcellrow(cells[i])
        col = getcellcol(cells[i])

        for dig in range(1, size + 1):
            # Sums and products can only grow, so stop once the target is passed
            if op == "+" and acc + dig > target:
                break
            if op == "x" and acc * dig > target:
                break

            clash = False
            for j in range(i):
                if cur[j] == dig and (getcellrow(cells[j]) == row or getcellcol(cells[j]) == col):
                    clash = True
                    break
            if clash:
                continue

            cur.append(dig)
            rec(i + 1, acc + dig if op == "+" else acc * dig)
            cur.pop()

    rec(0, 0 if op == "+" else 1)

    return res

# Backtracking search with constraint propagation
# Every cell keeps a bitmask of its possible digits and every region keeps the digit
# assignments that are still possible, narrowing each other down until nothing changes
# Then it branches on the cell with the fewest possible digits
# Stops after finding limit solutions, or after maxnodes steps if nonzero
# Returns (amount of solutions found, list of solutions found, whether it gave up)
def searchgrid(limit: int, maxnodes: int = 0):
    global gridsize
    global cellgroups
    global groupcells
    global grouptuples

    size = gridsize[0]
    total = gridsize[2]
    numgroups = len(groupcells)

    lines = []
    for i in range(size):
        lines.append([i * size + j for j in range(size)])
    for i in range(size):
        lines.append([j * size + i for j in range(size)])

    peers = []
    for cell in range(total):
        row = getcellrow(cell)
        col = getcellcol(cell)
        peers.append([row * size + j for j in range(size) if j != col] +
                     [j * size + col for j in range(size) if j != row])

    positions = [groupcells[cellgroups[cell]].index(cell) for cell in range(total)]
    state = {"count": 0, "solutions": [], "nodes": 0, "aborted": False}

    # Returns False if a contradiction was found
    def propagate(dom, alive, work):
        dirtyregions = set()
        dirtylines = set()

        while work or dirtyregions or dirtylines:
            while work:
                cell = work.pop()
                mask = dom[cell]
                if mask == 0:
                    return False

                dirtyregions.add(cellgroups[cell])
                dirtylines.add(getcellrow(cell))
                dirtylines.add(size + getcellcol(cell))

                # A cell with one digit left removes it from its row and column
                if mask & (mask - 1) == 0:
                    for peer in peers[cell]:
                        if dom[peer] & mask:
                            dom[peer] &= ~mask
                            if dom[peer] == 0:
                                return False
                            work.append(peer)

            if dirtylines:
                full = (1 << (size + 1)) - 2
                for line in dirtylines:
                    # once has the digits seen in the line, twice the ones seen more than once
                    once = 0
                    twice = 0
                    for cell in lines[line]:
                        once, twice = once | dom[cell], twice | (once & dom[cell])
                    if once != full:
                        return False

                    # A digit with only one place left in the line goes there
                    single = once & ~twice
                    if single:
                        for cell in lines[line]:
                            mask = dom[cell] & single
                            if mask:
                                if mask & (mask - 1):
                                    return False
                                if mask != dom[cell]:
                                    dom[cell] = mask
                                    work.append(cell)
                dirtylines = set()
                continue

            if dirtyregions:
                for group in dirtyregions:
                    cells = groupcells[group]
                    kept = []
                    for tup in alive[group]:
                        ok = True
                        for i in range(len(cells)):
                            if not (dom[cells[i]] >> tup[i]) & 1:
                                ok = False
                                break
                        if ok:
                            kept.append(tup)

                    if len(kept) == 0:
                        return False
                    alive[group] = kept

                    for i in range(len(cells)):
                        mask = 0
                        for tup in kept:
                            mask |= 1 << tup[i]
                        newmask = dom[cells[i]] & mask
                        if newmask != dom[cells[i]]:
                            dom[cells[i]] = newmask
                            work.append(cells[i])
                dirtyregions = set()

        return True

    def search(dom, alive):
        state["nodes"] += 1
        if maxnodes and state["nodes"] > maxnodes:
            state["aborted"] = True
            return

        # Pick the cell with the fewest possible digits, in the region with the fewest options
        best = -1
        bestkey = None
        for cell in range(total):
            count = bin(dom[cell]).count("1")
            if count > 1:
                key = (count, len(alive[cellgroups[cell]]))
                if bestkey is None or key < bestkey:
                    best = cell
                    bestkey = key

        if best == -1:
            state["count"] += 1
            state["solutions"].append([dom[cell].bit_length() - 1 for cell in range(total)])
            return

        for dig in range(1, size + 1):
            if not (dom[best] >> dig) & 1:
                continue

            newdom = dom.copy()
            newalive = alive.copy()
            newdom[best] = 1 << dig

            if propagate(newdom, newalive, [best]):
                search(newdom, newalive)

            if state["count"] >= limit or state["aborted"]:
                return

    dom = [((1 << (size + 1)) - 2)] * total
    alive = [list(tuples) for tuples in grouptuples]
    if propagate(dom, alive, list(range(total))):
        search(dom, alive)

    return (state["count"], state["solutions"], state["aborted"])

# Finds a random complete latin square
def generatesolution():
    global gridsize

    size = gridsize[0]
    vals = [0] * gridsize[2]
    rowused = [0] * size
    colused = [0] * size
    nodes = [0]

    def fill(cell):
        if cell == gridsize[2]:
            return True

        nodes[0] += 1
        if nodes[0] > 20000:
            return False

        row = getcellrow(cell)
        col = getcellcol(cell)

        digs = list(range(1, size + 1))
        random.shuffle(digs)

        for dig in digs:
            bit = 1 << dig
            if rowused[row] & bit or colused[col] & bit:
                continue

            vals[cell] = dig
            rowused[row] |= bit
            colused[col] |= bit

            if fill(cell + 1):
                return True

            vals[cell] = 0
            rowused[row] &= ~bit
            colused[col] &= ~bit

        return False

    if fill(0):
        return vals

    # Backup in case the search got stuck, shuffled version of a simple latin square
    rows = list(range(size))
    cols = list(range(size))
    syms = list(range(1, size + 1))
    random.shuffle(rows)
    random.shuffle(cols)
    random.shuffle(syms)

    return [syms[(rows[r] + cols[c]) % size] for r in range(size) for c in range(size)]

# Operations which can be used for a region with the given solution digits
def validops(digs: list, allowedops: str):
    if len(digs) == 1:
        return ["="]

    res = []
    if "a" in allowedops:
        res.append("+")
    if "m" in allowedops:
        res.append("x")

    if len(digs) == 2:
        if "s" in allowedops:
            res.append("-")
        if "d" in allowedops and max(digs) % min(digs) == 0:
            res.append("/")

    return res

# Makes sure a region has a valid operation and the right target for its cells
# A region with no usable operation is split into single cells
# Single cells are added as new regions at the end
def refreshregion(regions: list, ops: list, targets: list, solution: list, group: int, allowedops: str):
    cells = [cell for cell in range(len(regions)) if regions[cell] == group]
    digs = [solution[cell] for cell in cells]

    valid = validops(digs, allowedops)
    if not valid:
        for cell in cells[1:]:
            regions[cell] = len(ops)
            ops.append("=")
            targets.append(solution[cell])

        digs = digs[:1]
        valid = ["="]

    if ops[group] not in valid:
        ops[group] = random.choice(valid)

    targets[group] = evaluate(ops[group], digs)

def isconnected(cells: list):
    if len(cells) <= 1:
        return True

    left = set(cells)
    todo = [cells[0]]
    left.discard(cells[0])

    while todo:
        cell = todo.pop()
        for adj in getcelladjacent(cell):
            if adj in left:
                left.discard(adj)
                todo.append(adj)

    return len(left) == 0

# Takes a cell out of its region and makes it a single cell region
def splitcell(regions: list, ops: list, targets: list, solution: list, cell: int, allowedops: str):
    group = regions[cell]

    regions[cell] = len(ops)
    ops.append("=")
    targets.append(solution[cell])

    refreshregion(regions, ops, targets, solution, group, allowedops)

# Takes a cell out of the first region that allows it, keeping that region connected
# Cells are tried in the given order, and the other cells of its region after it
# Returns whether a cell was split off
def splitany(regions: list, ops: list, targets: list, solution: list, order: list, allowedops: str):
    size = gridsize[2]

    for cell in order:
        group = regions[cell]
        cells = [c for c in range(size) if regions[c] == group]
        if len(cells) == 1:
            continue

        candidates = [cell] + [c for c in cells if c != cell]
        for chosen in candidates:
            if isconnected([c for c in cells if c != chosen]):
                splitcell(regions, ops, targets, solution, chosen, allowedops)
                return True

    return False

# Whenever the board has a second solution, one of the cells where the solutions
# differ is turned into a given digit. If checking takes too long, a random cell
# in a large region is given instead, which makes the board easier to check
# This always ends, as a board where every cell is given only has one solution
# Returns whether the board was made unique
def makeunique(regions: list, ops: list, targets: list, solution: list, allowedops: str):
    size = gridsize[2]

    for step in range(size):
        setregions(regions, ops, targets)

        (count, solutions, aborted) = searchgrid(2, maxnodes)
        if count == 1 and not aborted:
            return True
        if count == 0 and not aborted:
            return False

        if count == 2:
            other = solutions[1] if solutions[0] == solution else solutions[0]
            order = [cell for cell in range(size) if other[cell] != solution[cell]]
            random.shuffle(order)
        else:
            sizes = [0] * len(ops)
            for region in regions:
                sizes[region] += 1
            order = list(range(size))
            order.sort(key=lambda c: -sizes[regions[c]] + random.random() * 1.5)

        if not splitany(regions, ops, targets, solution, order, allowedops):
            return False

    return False

def countsingles(regions: list):
    counts = {}
    for region in regions:
        counts[region] = counts.get(region, 0) + 1

    return sum(1 for region in counts if counts[region] == 1)

# Returns (regions, operations, targets, solution), or None if no board could be made
def generateboard(allowedops: str):
    global gridsize

    best = None
    bestsingles = 0

    for attempt in range(maxlayouts):
        solution = generatesolution()
        regions = generateregions()

        ops = [None] * (max(regions) + 1)
        targets = [0] * len(ops)

        group = 0
        while group < len(ops):
            refreshregion(regions, ops, targets, solution, group, allowedops)
            group += 1

        if not makeunique(regions, ops, targets, solution, allowedops):
            continue

        singles = countsingles(regions)
        if best is None or singles < bestsingles:
            best = (regions.copy(), ops.copy(), targets.copy(), solution)
            bestsingles = singles

        if bestsingles <= max(1, gridsize[2] // 8):
            break

    return best

def getboardstr(regions: list, ops: list, targets: list):
    global gridsize

    s = str(gridsize[0])
    for region in regions:
        s = s + " " + str(region + 1)
    for group in range(len(ops)):
        s = s + " " + str(targets[group]) + ("" if ops[group] == "=" else ops[group])

    return s

def main():
    global gridsize
    global maxregionsize
    global maxlayouts

    args = sys.argv[1:]

    size = 6
    count = 1
    allowedops = allops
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
        elif arg in ("--size", "--count", "--maxregion", "--tries"):
            if i + 1 >= len(args) or not args[i + 1].isdigit():
                print("Invalid syntax:", arg, "requires a non-negative number")
                return 1

            value = int(args[i + 1])
            if arg == "--size":
                size = value
            elif arg == "--count":
                count = value
            elif arg == "--tries":
                maxlayouts = value
            else:
                maxregionsize = value
            skipnext = True
        elif arg == "--allow":
            if i + 1 >= len(args):
                print("Invalid syntax: --allow requires opstr")
                return 1

            allowedops = args[i + 1]
            skipnext = True
        elif arg == "--disallow":
            if i + 1 >= len(args):
                print("Invalid syntax: --disallow requires opstr")
                return 1

            for c in args[i + 1]:
                allowedops = allowedops.replace(c, "")
            skipnext = True
        else:
            print("Invalid syntax: unknown argument", arg)
            return 1

    if size < 1 or size > 9:
        print("Invalid syntax: --size must be between 1 and 9")
        return 1

    if maxlayouts < 1:
        print("Invalid syntax: --tries must be positive")
        return 1

    if maxregionsize < 1:
        print("Invalid syntax: --maxregion must be positive")
        return 1

    allowedops = "".join(c for c in allops if c in allowedops)
    if allowedops == "":
        print("Invalid syntax: at least one operation must be allowed")
        return 1

    gridsize[0] = size
    gridsize[1] = size
    gridsize[2] = size * size

    sys.setrecursionlimit(max(1000, gridsize[2] * 2 + 100))

    for i in range(count):
        board = generateboard(allowedops)

        if board is None:
            print("Failed to generate a board", file=sys.stderr)
            return 1

        (regions, ops, targets, solution) = board

        line = getboardstr(regions, ops, targets)
        if outputsolution:
            line = line + " " + " ".join(str(dig) for dig in solution)

        print(line)

    return 0


if __name__ == "__main__":
    sys.exit(main())