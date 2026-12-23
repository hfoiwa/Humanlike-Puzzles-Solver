import sys
import os


#rows, columns, and total size
gridsize = [0, 0, 0]
# Each cell is "0" for empty, "1" for a tree and "2" for a tent
# While solving, "3" is used for a cell that can't have a tent
grid = []
# The amount of tents in each row, followed by the amount in each column
linecounts = []
# The cells of each line, the rows followed by the columns
linecells = []
# Cells sharing an edge with each cell
celladjacent = []
# Cells touching each cell in any direction, including diagonally
cellneighbors = []
# The trees next to each cell, and every tree
celltrees = []
treecells = []

allrules = "feoldms"

# Maximum amount of rules the s-rule may apply after its assumption
maxsearchdepth = 3


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A grid is given by two numbers (board row and column counts), followed by")
    print("the board (0 for empty and 1 for a tree) and the amount of tents in each row")
    print("and then in each column")
    print("Numbers are delimited by spaces, but the board can also be written as a single")
    print("string of digits")
    print("A file consists of lines of grids")
    print("")
    print("-h --help             Print this message")
    print("--output <file>       Outputs to file")
    print("--steps               Output steps along with solution")
    print("--start               Output starting grid along with solution")
    print("--format              Print tents and trees boards in a human-readable format")
    print("--allow <rulestr>     Only allow these rules to be used")
    print("--disallow <rulestr>  Don't allow these rules to be used")
    print("--rules               Print the rules used in --steps")
    print("--filter <filter>     Filter out certain boards")
    print("")
    print("The solution is the board with a 2 in each cell that has a tent")
    print("")
    print("A filter is a comma-separated list of expressions")
    print("For example 'steps<=50' filters out solutions which")
    print("take more than 50 steps")
    print("Filters support the following variables:")
    print("xsize                Board column count")
    print("ysize                Board row count")
    print("size                 Board size")
    print("trees                The amount of trees")
    print("steps                The total amount of steps")
    print("rules                The amount of unique rules used")
    print("numx                 The amount of times rule 'x' was used")

    return 0

def printrules():
    print("Rules are of form rule(args)")
    print("Cells are numbered from 0 in reading order")
    print("Lines are the rows followed by the columns, so with 8 rows and 8 columns")
    print("line 0 is the top row, line 7 the bottom row, line 8 the left column")
    print("and line 15 the right column")
    print("")
    print("f(l)         Line l has all of its tents, so the rest of its cells have none")
    print("e(l)         Line l has as many open cells as tents left, so all of them are tents")
    # For example 3 open cells in a row with nothing else open and 2 tents left,
    # the tents have to be at the ends since they can't touch
    print("l(l)         The tents left in line l can only fit in one way, which decides some cells")
    print("o(x,y)       The only possible tent for tree x is y")
    # If every possible tent of a tree touches a cell, that cell can't have a tent
    print("d(x,y1,...,yn) Every possible tent for tree x touches these cells")
    # If tents already have to use up all the trees around a cell, it can't be a tent
    print("m(x1,...,xn) Tents in these cells would leave a tent without a tree of its own")

    # For example s(5,2,o,14,2,f,6) means 5 can't have a tent (2), because then
    # o(14,2) followed by f(6) leaves a contradiction
    print("s(x,y,r1,...,rn) Cell x can't have y (2 for a tent, 0 for no tent), because assuming it")
    print("                 and then applying the rules r1,...,rn creates a contradiction")

def setgrid(gridstr: str):
    global grid
    global gridsize
    global linecounts
    global linecells
    global celladjacent
    global cellneighbors
    global celltrees
    global treecells

    grid.clear()
    linecounts.clear()
    linecells.clear()
    celladjacent.clear()
    cellneighbors.clear()
    celltrees.clear()
    treecells.clear()
    gridsize[0] = 0
    gridsize[1] = 0
    gridsize[2] = 0

    gridlist = gridstr.split()
    if len(gridlist) < 2 or not gridlist[0].isdigit() or not gridlist[1].isdigit():
        return

    gridsize[0] = int(gridlist[0])
    gridsize[1] = int(gridlist[1])
    gridsize[2] = gridsize[0] * gridsize[1]

    # The board can be given digit by digit or as longer strings of digits
    pos = 2
    while pos < len(gridlist) and len(grid) < gridsize[2]:
        grid.extend(gridlist[pos])
        pos += 1

    for token in gridlist[pos:pos + gridsize[0] + gridsize[1]]:
        linecounts.append(int(token) if token.isdigit() else -1)

    if len(grid) != gridsize[2]:
        return

    for cell in range(gridsize[2]):
        celladjacent.append(getcelladjacent(cell))
        cellneighbors.append(getcellneighbors(cell))

    for r in range(gridsize[0]):
        linecells.append([r * gridsize[1] + c for c in range(gridsize[1])])
    for c in range(gridsize[1]):
        linecells.append([r * gridsize[1] + c for r in range(gridsize[0])])

    for cell in range(gridsize[2]):
        celltrees.append([adj for adj in celladjacent[cell] if grid[adj] == "1"])
        if grid[cell] == "1":
            treecells.append(cell)

def validategrid(printerr: bool = True):
    global grid
    global gridsize
    global linecounts

    if len(gridsize) != 3 or gridsize[0] <= 0 or gridsize[1] <= 0:
        if printerr:
            print("Invalid grid: dimensions must be positive")
        return False

    if len(grid) != gridsize[2]:
        if printerr:
            print("Invalid grid: ", grid, "\nGrid is incorrect size")
        return False

    for i in range(len(grid)):
        if grid[i] == "2":
            if printerr:
                print("Invalid grid: ", grid, "\nThe starting grid can't have tents")
            return False
        if grid[i] != "0" and grid[i] != "1":
            if printerr:
                print("Invalid grid: ", grid, "\nGrid must contain only 0 and 1")
            return False

    if len(linecounts) != gridsize[0] + gridsize[1]:
        if printerr:
            print("Invalid grid: expected", gridsize[0] + gridsize[1], "tent counts")
        return False

    for count in linecounts:
        if count < 0:
            if printerr:
                print("Invalid grid: tent counts must be non-negative numbers")
            return False

    if sum(linecounts[:gridsize[0]]) != len(treecells) or sum(linecounts[gridsize[0]:]) != len(treecells):
        if printerr:
            print("Invalid grid: the tent counts must add up to the amount of trees")
        return False

    return True

def verifysolution(grid):
    global gridsize
    global linecounts
    global linecells
    global cellneighbors
    global treecells

    tents = [cell for cell in range(gridsize[2]) if grid[cell] == "2"]

    if len(tents) != len(treecells):
        return False

    for tent in tents:
        for neighbor in cellneighbors[tent]:
            if grid[neighbor] == "2":
                return False

    for line in range(len(linecounts)):
        if sum(1 for cell in linecells[line] if grid[cell] == "2") != linecounts[line]:
            return False

    return canmatchtents(tents)

def filtergrid(filter: str, steps: list, start: list, gridsize: list):
    translation = str.maketrans("", "", " \t\n\r")
    filter = filter.translate(translation)

    if filter == "":
        return True

    variables = {"xsize" : gridsize[1], "ysize" : gridsize[0], "size" : gridsize[2], "trees" : 0, "steps" : len(steps), "rules" : 0}
    for rule in allrules:
        variables["num" + rule] = 0
    
    for step in steps:
        key = "num" + step[0]
        variables[key] += 1
        if variables[key] == 1:
            variables["rules"] += 1

    for cell in start:
        if cell == "1":
            variables["trees"] += 1


    subfilters = filter.split(",")

    for subfilter in subfilters:
        leftside = ""
        comparator = ""
        rightside = ""
        phase = 0

        for i in range(len(subfilter)):
            c = subfilter[i]

            if c == ">" or c == "<" or c == "=":
                if phase == 2:
                    return True # If invalid filter, default to True
                phase = 1
                comparator = comparator + c
            elif phase == 0:
                leftside = leftside + c
            else:
                rightside = rightside + c
                phase = 2

        if leftside == "" or rightside == "":
            return True

        leftval = 0
        rightval = 0
        if variables.get(leftside, None) != None:
            leftval = variables.get(leftside)
        elif leftside.isdigit():
            leftval = int(leftside)
        else:
            return True
        if variables.get(rightside, None) != None:
            rightval = variables.get(rightside)
        elif rightside.isdigit():
            rightval = int(rightside)
        else:
            return True

        res = False
        if comparator == ">":
            res = leftval > rightval
        elif comparator == "<":
            res = leftval < rightval
        elif comparator == ">=":
            res = leftval >= rightval
        elif comparator == "<=":
            res = leftval <= rightval
        elif comparator == "==":
            res = leftval == rightval
        else:
            return True

        if res == True:
            continue
        else:
            return False


    return True

def getgridstr(grid, formatted = False, withsize = False, withcounts = False):
    global gridsize
    global linecounts

    # Cells that can't have a tent are shown as empty
    cells = ["0" if cell == "3" else cell for cell in grid]

    s = ""
    if not formatted:
        if withsize:
            s = f"{gridsize[0]} {gridsize[1]} "
        s = s + " ".join(cells)
        if withcounts:
            s = s + " " + " ".join(str(count) for count in linecounts)

    else:
        width = max([1] + [len(str(count)) for count in linecounts])

        if withsize:
            s = f"{gridsize[0]} {gridsize[1]}\n"

        for i in range(len(cells)):
            s = s + f" {cells[i].rjust(width)} "
            if i%(gridsize[1]) == (gridsize[1] - 1):
                if withcounts:
                    s = s + f"| {linecounts[i//gridsize[1]]}"
                s = s + "\n"

        if withcounts:
            s = s + "-" * ((width + 2) * gridsize[1]) + "\n"
            for c in range(gridsize[1]):
                s = s + f" {str(linecounts[gridsize[0] + c]).rjust(width)} "
            s = s + "\n"

    return s

def gridsolved():
    global grid
    global treecells

    return sum(1 for cell in grid if cell == "2") == len(treecells)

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

# Tents can only be next to trees
def resetgridparams():
    global grid
    global gridsize
    global celltrees

    for cell in range(gridsize[2]):
        if grid[cell] == "0" and not celltrees[cell]:
            grid[cell] = "3"

# Places a tent, which means none of the cells around it can have one
def placetent(cell: int):
    global grid
    global cellneighbors

    grid[cell] = "2"
    for neighbor in cellneighbors[cell]:
        if grid[neighbor] == "0":
            grid[neighbor] = "3"

# Returns the amount of tents in a line and its cells that are still open
def getlinestate(line: int):
    global grid
    global linecells

    placed = 0
    undecided = []
    for cell in linecells[line]:
        if grid[cell] == "2":
            placed += 1
        elif grid[cell] == "0":
            undecided.append(cell)

    return (placed, undecided)

# The most tents that can still fit in the open cells of a line
# Tents can't touch, so a group of n open cells in a row has room for (n + 1) // 2
def getlinecapacity(line: int):
    global grid
    global linecells

    capacity = 0
    run = 0
    for cell in linecells[line]:
        if grid[cell] == "0":
            run += 1
        else:
            capacity += (run + 1) // 2
            run = 0

    return capacity + (run + 1) // 2

# Gives each of the tents its own tree next to it
# Returns the tent given to each tree, or None if some tent can't get one
def matchtents(tents: list):
    global celltrees

    owner = {}

    def assign(tent, seen):
        for tree in celltrees[tent]:
            if tree not in seen:
                seen.add(tree)
                if tree not in owner or assign(owner[tree], seen):
                    owner[tree] = tent
                    return True

        return False

    for tent in tents:
        if not assign(tent, set()):
            return None

    return owner

def canmatchtents(tents: list):
    return matchtents(tents) is not None

# Checks if each tree can be given its own tent from the tents and open cells next to it
# Returns None if that's possible, otherwise the cells without tents that stop it
def gettreeblockers():
    global grid
    global celladjacent
    global treecells

    owner = {}

    def assign(tree, seen):
        for cell in celladjacent[tree]:
            if (grid[cell] == "0" or grid[cell] == "2") and cell not in seen:
                seen.add(cell)
                if cell not in owner or assign(owner[cell], seen):
                    owner[cell] = tree
                    return True

        return False

    for tree in treecells:
        seen = set()
        if not assign(tree, seen):
            # These trees all want the same few cells, which are all taken
            blocked = {tree} | {owner[cell] for cell in seen}
            return {adj for other in blocked for adj in celladjacent[other] if grid[adj] == "3"}

    return None

# A contradiction is a line with too many tents or without room for the tents it needs,
# or tents and trees that can't be paired up
# Returns the cells without tents that prove it, or None if there is no contradiction
def getcontradiction():
    global grid
    global gridsize
    global linecounts
    global linecells

    for line in range(len(linecounts)):
        (placed, undecided) = getlinestate(line)
        needed = linecounts[line] - placed

        if needed < 0:
            return set()
        if needed > getlinecapacity(line):
            return {cell for cell in linecells[line] if grid[cell] == "3"}

    tents = [cell for cell in range(gridsize[2]) if grid[cell] == "2"]
    if not canmatchtents(tents):
        return set()

    return gettreeblockers()

# Whether a cell is already known to have no tent just because of the placed tents,
# meaning no tree is next to it or a tent is touching it
def isruledoutbygrid(cell: int):
    global grid
    global celltrees
    global cellneighbors

    if not celltrees[cell]:
        return True

    return any(grid[neighbor] == "2" for neighbor in cellneighbors[cell])

# Applies changes from a rule, which are (cell, "2" for a tent or "3" for no tent)
# Returns (True, set()) or, if a change turns out to be impossible,
# (False, the cells without tents that prove it)
def applychanges(changes):
    global grid

    for (cell, state) in changes:
        if state == "2":
            if grid[cell] == "2":
                continue
            if grid[cell] != "0":
                return (False, {cell})

            placetent(cell)
        else:
            if grid[cell] == "2":
                return (False, set())
            if grid[cell] == "0":
                grid[cell] = "3"

    return (True, set())

# Rules are generators giving every way they apply as
# (step string, changes, the cells without tents the step relies on)
# Only the first one is used when solving

# Line l has all its tents
def findf(rules: str):
    global linecounts

    for line in range(len(linecounts)):
        (placed, undecided) = getlinestate(line)

        if undecided and placed == linecounts[line]:
            yield (f"f({line})", [(cell, "3") for cell in undecided], set())

# Line l has as many open cells as tents left
def finde(rules: str):
    global grid
    global linecounts
    global linecells

    for line in range(len(linecounts)):
        (placed, undecided) = getlinestate(line)

        if undecided and linecounts[line] - placed == len(undecided):
            premises = {cell for cell in linecells[line] if grid[cell] == "3"}
            yield (f"e({line})", [(cell, "2") for cell in undecided], premises)

# A tree with only one cell left for its tent
def findo(rules: str):
    global grid
    global celladjacent
    global treecells

    for tree in treecells:
        options = [adj for adj in celladjacent[tree] if grid[adj] == "0" or grid[adj] == "2"]

        if len(options) == 1 and grid[options[0]] == "0":
            premises = {adj for adj in celladjacent[tree] if grid[adj] == "3"}
            yield (f"o({tree},{options[0]})", [(options[0], "2")], premises)

# The tents left in a line fit in exactly one way, which decides some of the cells
# For example 3 open cells in a row and 2 tents left have to be tent, no tent, tent
def findl(rules: str):
    global grid
    global linecounts
    global linecells

    for line in range(len(linecounts)):
        (placed, undecided) = getlinestate(line)
        needed = linecounts[line] - placed

        if needed <= 0 or not undecided:
            continue

        # Groups of open cells next to each other
        runs = []
        run = []
        for cell in linecells[line]:
            if grid[cell] == "0":
                run.append(cell)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)

        # If the tents left use all of the room, every group is filled as much as possible
        if sum((len(run) + 1) // 2 for run in runs) != needed:
            continue

        # A group with an odd length can only be filled by every other cell, starting with the first
        changes = []
        for run in runs:
            if len(run) % 2 == 1:
                for i in range(len(run)):
                    changes.append((run[i], "2" if i % 2 == 0 else "3"))

        if changes:
            premises = {cell for cell in linecells[line] if grid[cell] == "3"}
            yield (f"l({line})", changes, premises)

# Every possible tent of a tree touches the same cells, so those can't have tents
def findd(rules: str):
    global grid
    global celladjacent
    global cellneighbors
    global treecells

    for tree in treecells:
        # A tree with a tent next to it could be using that one
        if any(grid[adj] == "2" for adj in celladjacent[tree]):
            continue

        options = [adj for adj in celladjacent[tree] if grid[adj] == "0"]
        if len(options) < 2:
            continue

        common = set(cellneighbors[options[0]])
        for option in options[1:]:
            common &= set(cellneighbors[option])

        common = sorted(cell for cell in common if grid[cell] == "0" and cell not in options)

        if common:
            cellstr = ",".join(str(cell) for cell in common)
            premises = {adj for adj in celladjacent[tree] if grid[adj] == "3"}
            yield (f"d({tree},{cellstr})", [(cell, "3") for cell in common], premises)

# A tent in these cells would need a tree, but the placed tents already need all of
# the trees it could use
def findm(rules: str):
    global grid
    global gridsize

    tents = [cell for cell in range(gridsize[2]) if grid[cell] == "2"]
    if not canmatchtents(tents):
        return

    blocked = [cell for cell in range(gridsize[2]) if grid[cell] == "0" and not canmatchtents(tents + [cell])]

    if blocked:
        cellstr = ",".join(str(cell) for cell in blocked)
        yield (f"m({cellstr})", [(cell, "3") for cell in blocked], set())

# Assumes a cell has a state and applies up to maxsearchdepth rules
# Returns (rule strings, the cells without tents the contradiction relies on that were
# already known before the assumption) or None if no contradiction is found
# Modifies the grid, so the caller has to restore it
def findcontradiction(cell: int, assumed: str, subrules: str, basegrid: list):
    global grid

    def external(facts):
        return {other for other in facts if basegrid[other] == "3"}

    if assumed == "2":
        placetent(cell)
    else:
        grid[cell] = "3"

    steps = []
    premises = set()

    facts = getcontradiction()
    if facts is not None:
        return (steps, external(facts))

    for _ in range(maxsearchdepth):
        (success, step, changes, stepfacts) = applyrules(subrules)
        if not success:
            return None

        steps.append(step)
        premises |= stepfacts

        (ok, facts) = applychanges(changes)
        if not ok:
            return (steps, external(premises | facts))

        facts = getcontradiction()
        if facts is not None:
            return (steps, external(premises | facts))

    return None

# Proof by contradiction: if assuming a cell has a tent (or has none) leads to a
# contradiction using the other rules, it has to be the other way around
# Cells with the fewest possible tents for the trees around them are tried first
def finds(rules: str):
    global grid
    global gridsize
    global celladjacent
    global celltrees

    subrules = "feoldm" if rules == "*" else rules.replace("s", "")

    savedgrid = grid.copy()

    def getoptions(cell):
        counts = []
        for tree in celltrees[cell]:
            counts.append(sum(1 for adj in celladjacent[tree] if savedgrid[adj] == "0" or savedgrid[adj] == "2"))
        return min(counts)

    cells = [cell for cell in range(gridsize[2]) if savedgrid[cell] == "0"]
    cells.sort(key=getoptions)

    for cell in cells:
        for assumed in ("2", "3"):
            found = findcontradiction(cell, assumed, subrules, savedgrid)

            grid[:] = savedgrid

            if found is None:
                continue

            (steps, premises) = found

            stepstr = f"s({cell},{'2' if assumed == '2' else '0'}"
            for step in steps:
                stepstr += "," + step[0] + "," + step[2:-1]
            stepstr += ")"

            yield (stepstr, [(cell, "3" if assumed == "2" else "2")], premises)
            return

rulefinders = {"f": findf, "e": finde, "o": findo, "l": findl, "d": findd, "m": findm, "s": finds}

# Every way the allowed rules apply, one rule after the other
def getrulematches(rules: str = "*"):
    for rule in allrules:
        if rules == "*" or rule in rules:
            for match in rulefinders[rule](rules):
                yield match

# Returns (whether a rule applied, the step, the changes, the cells without tents the step relies on)
def applyrules(rules: str = "*"):
    for (step, changes, premises) in getrulematches(rules):
        return (True, step, changes, premises)

    return (False, "", [], set())



# Replay a single step against the current grid (for trimming / reordering).
def applystep(step: str):
    global grid

    if not step or len(step) < 3 or step[1] != "(" or step[-1] != ")":
        return

    rule = step[0]
    args = step[2:-1].split(",") if step[2:-1] else []

    if rule == "f":
        if not args:
            return
        line = int(args[0])
        (_, undecided) = getlinestate(line)
        for cell in undecided:
            if grid[cell] == "0":
                grid[cell] = "3"
    elif rule == "e":
        if not args:
            return
        line = int(args[0])
        (_, undecided) = getlinestate(line)
        for cell in undecided:
            if grid[cell] == "0":
                placetent(cell)
    elif rule == "o":
        if len(args) < 2:
            return
        cell = int(args[1])
        if grid[cell] == "0":
            placetent(cell)
    elif rule == "l":
        if not args:
            return
        line = int(args[0])
        (placed, undecided) = getlinestate(line)
        needed = linecounts[line] - placed
        if needed <= 0 or not undecided:
            return
        runs = []
        run = []
        for cell in linecells[line]:
            if grid[cell] == "0":
                run.append(cell)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
        if sum((len(r) + 1) // 2 for r in runs) != needed:
            return
        for run in runs:
            if len(run) % 2 == 1:
                for i in range(len(run)):
                    if i % 2 == 0:
                        if grid[run[i]] == "0":
                            placetent(run[i])
                    else:
                        if grid[run[i]] == "0":
                            grid[run[i]] = "3"
    elif rule == "d":
        if len(args) < 2:
            return
        blocked = [int(a) for a in args[1:]]
        for cell in blocked:
            if grid[cell] == "0":
                grid[cell] = "3"
    elif rule == "m":
        blocked = [int(a) for a in args]
        for cell in blocked:
            if grid[cell] == "0":
                grid[cell] = "3"
    elif rule == "s":
        # Only apply the conclusion; internal chain has variable arity
        if len(args) < 2:
            return
        cell = int(args[0])
        if grid[cell] != "0":
            return
        assumed_tent = args[1] == "2"
        if assumed_tent:
            grid[cell] = "3"
        else:
            placetent(cell)


def trimsteps(steps: list, start: list):
    """Remove redundant steps and push pure rule-out steps as late as possible."""
    global grid

    solved = grid.copy()

    def sequence_solves(seq):
        grid[:] = start
        resetgridparams()
        for st in seq:
            applystep(st)
        return gridsolved() and verifysolution(grid)

    if not sequence_solves(steps):
        grid[:] = solved
        return steps

    keep = [True] * len(steps)
    for i in range(len(steps) - 1, -1, -1):
        keep[i] = False
        trial = [steps[j] for j in range(len(steps)) if keep[j]]
        if not sequence_solves(trial):
            keep[i] = True
    trimmed = [steps[i] for i in range(len(steps)) if keep[i]]

    # Prefer tent-placing steps when both are applicable
    grid[:] = start
    resetgridparams()
    remaining = list(trimmed)
    reordered = []
    while remaining:
        candidates = []
        for s in remaining:
            before = grid.copy()
            applystep(s)
            changed = grid != before
            places = sum(1 for c in grid if c == "2") > sum(1 for c in before if c == "2")
            grid[:] = before
            if changed:
                candidates.append((s, not places))
        if not candidates:
            reordered.extend(remaining)
            break
        preferred = [c for c in candidates if not c[1]]
        chosen = (preferred if preferred else candidates)[0][0]
        applystep(chosen)
        reordered.append(chosen)
        remaining.remove(chosen)

    if not (gridsolved() and verifysolution(grid)):
        grid[:] = solved
        return trimmed

    # Slide pure rule-out steps as far right as possible
    pure_flags = []
    grid[:] = start
    resetgridparams()
    for st in reordered:
        before_t = sum(1 for c in grid if c == "2")
        applystep(st)
        after_t = sum(1 for c in grid if c == "2")
        pure_flags.append(after_t == before_t)

    i = 0
    while i < len(reordered):
        if not pure_flags[i]:
            i += 1
            continue
        best = i
        for j in range(i + 1, len(reordered) + 1):
            trial = reordered[:i] + reordered[i+1:j] + [reordered[i]] + reordered[j:]
            if sequence_solves(trial):
                best = j - 1
            else:
                break
        if best != i:
            step = reordered.pop(i)
            flag = pure_flags.pop(i)
            reordered.insert(best, step)
            pure_flags.insert(best, flag)
            i = best + 1
        else:
            i += 1

    if not sequence_solves(reordered):
        grid[:] = solved
        return trimmed

    grid[:] = solved
    return reordered


def solvegrid(output: bool = False, outputargs = ["", False, False, False, False, "*", ""]):
    global grid
    global gridsize

    start = grid.copy()
    steps = []
    resetgridparams()

    # Steps that only ruled out tents are kept here until a step that
    # places a tent needs them, so unnecessary steps never end up in the output
    # Each step is stored as (step string, cells without tents it relies on)
    allsteps = []
    pending = []
    # Ids of the steps that are kept, the final steps are these in the order they were found
    kept = []
    # The step that ruled out a tent in each cell, not set for the cells next to no tree
    ruledoutby = {}

    while not gridsolved():
        (success, dostep, changes, premises) = applyrules(outputargs[5])

        if not success:
            if outputargs[3]:
                print("Failed to solve tents and trees:", ("\n" if outputargs[4] else " "), getgridstr(start, outputargs[4]), sep="")
            return 1

        # Cells already ruled out by placed tents don't depend on any earlier step
        premises = {cell for cell in premises if not isruledoutbygrid(cell)}

        beforegrid = grid.copy()

        (ok, _) = applychanges(changes)
        if not ok:
            if outputargs[3]:
                print("Failed to solve tents and trees:", ("\n" if outputargs[4] else " "), getgridstr(start, outputargs[4]), sep="")
            return 1

        stepid = len(allsteps)
        allsteps.append((dostep, premises))

        for cell in range(gridsize[2]):
            if beforegrid[cell] == "0" and grid[cell] == "3":
                ruledoutby[cell] = stepid

        if not any(change[1] == "2" for change in changes):
            pending.append(stepid)
            continue

        # This step placed a tent, so find the pending steps it depends on
        needed = set()
        todo = [ruledoutby.get(cell) for cell in premises]
        while todo:
            dep = todo.pop()
            if dep is None or dep not in pending or dep in needed:
                continue

            needed.add(dep)
            todo.extend(ruledoutby.get(cell) for cell in allsteps[dep][1])

        for dep in needed:
            pending.remove(dep)

        kept.extend(needed)
        kept.append(stepid)

    # Keeping the original order means every step still works when it is replayed
    # after only the kept steps
    steps = [allsteps[stepid][0] for stepid in sorted(kept)]

    steps = trimsteps(steps, start)

    if not verifysolution(grid):
        if outputargs[3]:
            print("Failed to solve tents and trees:", ("\n" if outputargs[4] else " "), getgridstr(start, outputargs[4]), sep="")
        return 1

    if not filtergrid(outputargs[6], steps, start, gridsize):
        return grid

    if output:
        if outputargs[0] == "":
            if outputargs[2]:
                print(getgridstr(start, outputargs[4], True, True) + (" " if not outputargs[4] else "\n"), end="")

            print(getgridstr(grid, outputargs[4]), end="")

            if outputargs[1]:
                for step in steps:
                    print((" " if not outputargs[4] else "\n") + step, end="")
            print("")
        else:
            with open(outputargs[0], "a") as file:
                if outputargs[2]:
                    file.write(getgridstr(start, outputargs[4], True, True) + (" " if not outputargs[4] else "\n"))

                file.write(getgridstr(grid, outputargs[4]))

                if outputargs[1]:
                    for step in steps:
                        file.write((" " if not outputargs[4] else "\n") + step)
                file.write("\n")

    return grid


def main():
    global grid

    args = sys.argv[1:]

    if not args:
        printhelp()
        return 0

    mainarg = ""

    outputfile = ""
    outputsteps = False
    outputstart = False
    formatboards = False
    allowedrules = allrules
    solutionfilter = ""

    skipnext = False

    for i in range(0, len(args)):
        if skipnext:
            skipnext = False
            continue
        arg = args[i]

        if arg == "--output":
            if i + 1 >= len(args):
                print("Invalid syntax: --output requires file")
                return 1

            outputfile = args[i + 1]
            skipnext = True
        elif arg == "--steps":
            outputsteps = True
        elif arg == "--start":
            outputstart = True
        elif arg == "--format":
            formatboards = True
        elif arg == "--allow":
            if i + 1 >= len(args):
                print("Invalid syntax: --allow requires ruleset")
                return 1

            allowedrules = args[i + 1]
            skipnext = True
        elif arg == "--disallow":
            if i + 1 >= len(args):
                print("Invalid syntax: --disallow requires ruleset")
                return 1

            for c in args[i + 1]:
                allowedrules = allowedrules.replace(c, "")
            skipnext = True
        elif arg == "-h" or arg == "--help":
            printhelp()
            return 0
        elif arg == "--rules":
            printrules()
            return 0
        elif arg == "--filter":
            if i + 1 >= len(args):
                print("Invalid syntax: --filter requires an argument")
                return 1

            solutionfilter = args[i+1]
            skipnext = True
        else:
            mainarg = arg.rstrip()
            break


    if allowedrules == allrules:
        allowedrules = "*"


    if os.path.isfile(mainarg):
        with open(mainarg, "r") as file:
            for line in file:

                setgrid(line.rstrip())
                if not validategrid(False):
                    continue

                solvegrid(True, [outputfile, outputsteps, outputstart, False, formatboards, allowedrules, solutionfilter])

    else:
        setgrid(mainarg)
        if not validategrid(True):
            print("Couldn't parse ", mainarg)
            print("Invalid filename or grid")
            return 1

        solvegrid(True, [outputfile, outputsteps, outputstart, False, formatboards, allowedrules, solutionfilter])




if __name__ == "__main__":
    main()