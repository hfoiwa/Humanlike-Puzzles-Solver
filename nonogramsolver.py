import sys
import os


#rows, columns, and total size
gridsize = [0, 0, 0]
# 0 is an unknown cell, 1 is a filled cell and 2 is an empty cell
grid = []
# The cells of every line, first each row from the top and then each column from the left
lines = []
# The clue of every line, as a tuple of block lengths
clues = []
gridline = ""
# Remembers what can be told about a line for the cells it had
linecache = {}

allrules = "efomgbls"

# Maximum amount of rules the s-rule may apply after its assumption
# Shorter chains are always tried first
maxsearchdepth = 6


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A grid is given by the amount of rows and the amount of columns, followed by")
    print("the clue of every column from left to right, and then the clue of every row")
    print("from top to bottom")
    print("A clue is the lengths of the blocks of filled cells in the line, separated by")
    print("commas, or 0 if the line has no filled cells")
    print("Numbers are delimited by spaces, anything after the clues is ignored")
    print("A file consists of lines of grids")
    print("")
    print("For example, a 3 row and 4 column grid:")
    print("3 4 1 2 1,1 1 4 1,1 3")
    print("")
    print("-h --help             Print this message")
    print("--output <file>       Outputs to file")
    print("--steps               Output steps along with solution")
    print("--start               Output starting grid along with solution")
    print("--format              Print nonograms in a human-readable format")
    print("--allow <rulestr>     Only allow these rules to be used")
    print("--disallow <rulestr>  Don't allow these rules to be used")
    print("--rules               Print the rules used in --steps")
    print("--filter <filter>     Filter out certain nonograms")
    print("")
    print("The solution is printed as 1 for a filled cell and 0 for an empty one")
    print("")
    print("A filter is a comma-separated list of expressions")
    print("For example 'steps<=50' filters out solutions which")
    print("take more than 50 steps")
    print("Filters support the following variables:")
    print("xsize                Board column count")
    print("ysize                Board row count")
    print("size                 Board size")
    print("filled               The amount of filled cells")
    print("steps                The total amount of steps")
    print("rules                The amount of unique rules used")
    print("numx                 The amount of times rule 'x' was used")

    return 0

def printrules():
    print("Rows are called r0, r1, ... from the top and columns c0, c1, ... from the left")
    print("Cells are numbered from 0 in reading order")
    print("Rules are of form rule(args)")
    print("")
    print("e(L)         The clue of line L is 0, so all of its cells are empty")
    print("f(L)         The blocks of line L and the gaps they need take up the whole line")
    print("o(L)         Overlap: when the blocks of line L are pushed as far to the start and")
    print("             as far to the end as they go, some cells are in the same block both ways,")
    print("             so they are filled")
    print("m(L)         A run of filled cells in line L as long as the longest block is a whole")
    print("             block, so the cells next to it are empty")
    print("g(L)         Between empty cells (or the edges) of line L, a space that is shorter")
    print("             than the shortest block can't have any, so it is empty")
    print("b(L)         The first (last) cell of line L is filled, so the first (last) block starts")
    print("             (ends) there, which fills the whole block and leaves the cell after it empty")
    print("l(L)         Line logic: with the clue of line L and the cells already known in it,")
    print("             some cells are the same in every way the blocks can be placed")
    # For example s(5,1,l,r2,m,c3) means cell 5 can't be filled, because then
    # l(r2) followed by m(c3) leaves a line with no way to place its blocks
    print("s(x,y,r1,...,rn) Cell x can't be y (1 is filled and 0 is empty), because assuming it")
    print("                 and then applying the rules r1,...,rn leaves a line where the blocks")
    print("                 can't be placed")

def getlinename(line: int):
    global gridsize

    if line < gridsize[0]:
        return "r" + str(line)
    return "c" + str(line - gridsize[0])

def getlinefromname(name: str):
    global gridsize

    if name[0] == "r":
        return int(name[1:])
    return gridsize[0] + int(name[1:])

def parseclue(token: str):
    parts = token.split(",")

    if not all(part.isdigit() for part in parts):
        return None

    blocks = [int(part) for part in parts]
    if blocks == [0]:
        return ()
    if 0 in blocks:
        return None

    return tuple(blocks)

def setlines():
    global gridsize
    global lines

    rows = gridsize[0]
    cols = gridsize[1]

    lines.clear()
    for i in range(rows):
        lines.append([i * cols + j for j in range(cols)])
    for j in range(cols):
        lines.append([i * cols + j for i in range(rows)])

# Returns False if the grid can't even be parsed
def setgrid(gridstr: str):
    global grid
    global gridsize
    global lines
    global clues
    global gridline
    global linecache

    grid.clear()
    lines.clear()
    clues.clear()
    linecache.clear()
    gridsize[0] = gridsize[1] = gridsize[2] = 0
    gridline = ""

    gridlist = gridstr.split()
    if len(gridlist) < 2 or not gridlist[0].isdigit() or not gridlist[1].isdigit():
        return False

    rows = int(gridlist[0])
    cols = int(gridlist[1])
    if rows <= 0 or cols <= 0 or len(gridlist) < 2 + rows + cols:
        return False

    # The clues of the columns come first, then the clues of the rows
    parsed = []
    for token in gridlist[2:2 + rows + cols]:
        clue = parseclue(token)
        if clue is None:
            return False
        parsed.append(clue)

    gridsize[0] = rows
    gridsize[1] = cols
    gridsize[2] = rows * cols

    setlines()
    clues.extend(parsed[cols:])
    clues.extend(parsed[:cols])

    gridline = " ".join(gridlist[:2 + rows + cols])
    grid.extend([0] * gridsize[2])

    return True

def validategrid(printerr: bool = True):
    global gridsize
    global lines
    global clues

    rows = gridsize[0]
    cols = gridsize[1]

    if rows <= 0 or cols <= 0 or len(lines) != rows + cols or len(clues) != rows + cols:
        if printerr:
            print("Invalid grid: clue data is incorrect size")
        return False

    for line in range(len(lines)):
        needed = sum(clues[line]) + max(0, len(clues[line]) - 1)
        if needed > len(lines[line]):
            if printerr:
                print("Invalid grid: the blocks of", getlinename(line), "don't fit in the line")
            return False

    if sum(sum(clue) for clue in clues[:rows]) != sum(sum(clue) for clue in clues[rows:]):
        if printerr:
            print("Invalid grid: the rows and columns have different amounts of filled cells")
        return False

    return True

def verifysolution(vals: list):
    global lines
    global clues

    if 0 in vals:
        return False

    for line in range(len(lines)):
        blocks = []
        run = 0
        for cell in lines[line]:
            if vals[cell] == 1:
                run += 1
            elif run > 0:
                blocks.append(run)
                run = 0
        if run > 0:
            blocks.append(run)

        if tuple(blocks) != clues[line]:
            return False

    return True

def filtergrid(filter: str, steps: list, start: list, gridsize: list):
    translation = str.maketrans("", "", " \t\n\r")
    filter = filter.translate(translation)

    if filter == "":
        return True

    variables = {"xsize" : gridsize[1], "ysize" : gridsize[0], "size" : gridsize[2], "filled" : grid.count(1), "steps" : len(steps), "rules" : 0}
    for rule in allrules:
        variables["num" + rule] = 0

    for step in steps:
        key = "num" + step[0]
        variables[key] += 1
        if variables[key] == 1:
            variables["rules"] += 1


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

def getcluestr(clue: tuple):
    if len(clue) == 0:
        return "0"
    return " ".join(str(block) for block in clue)

# Prints the grid, filled cells are 1 and everything else is 0
# when formatted, the clues are printed around the grid, with # for filled cells,
# . for empty cells and nothing for unknown cells
def getgridstr(grid, formatted = False):
    global gridsize
    global clues

    if not formatted:
        return " ".join("1" if dig == 1 else "0" for dig in grid)

    rows = gridsize[0]
    cols = gridsize[1]

    rowtexts = [getcluestr(clues[row]) for row in range(rows)]
    width = max(len(text) for text in rowtexts)
    colclues = [list(clues[rows + col]) if clues[rows + col] else [0] for col in range(cols)]
    height = max(len(clue) for clue in colclues)

    res = []
    for h in range(height):
        text = " " * (width + 2)
        for col in range(cols):
            pad = height - len(colclues[col])
            text += (str(colclues[col][h - pad]) if h >= pad else "").rjust(3)
        res.append(text.rstrip())

    for row in range(rows):
        text = rowtexts[row].rjust(width) + " |"
        for col in range(cols):
            dig = grid[row * cols + col]
            text += " # " if dig == 1 else (" . " if dig == 2 else "   ")
        res.append(text.rstrip())

    return "\n".join(res)

def gridsolved():
    return not (0 in grid)

# Works out which cells of a line are the same in every way of placing its blocks that
# fits the cells that are known. values is the cell values of the line (0, 1 or 2)
# Returns the values of the line with the cells that are known now, or None
# if the blocks can't be placed
def solveline(values: tuple, clue: tuple):
    global linecache

    key = (values, clue)
    if key in linecache:
        return linecache[key]

    size = len(values)
    count = len(clue)

    canfill = [dig != 2 for dig in values]
    canempty = [dig != 1 for dig in values]

    # Prefix counts of cells which can't be filled, to check if a block fits in a stretch
    nofill = [0] * (size + 1)
    for i in range(size):
        nofill[i + 1] = nofill[i] + (0 if canfill[i] else 1)

    def fits(start, end):
        return nofill[end] - nofill[start] == 0

    # before[j][i]: the first j blocks fit in the first i cells
    before = [[False] * (size + 1) for _ in range(count + 1)]
    before[0][0] = True
    for i in range(1, size + 1):
        before[0][i] = before[0][i - 1] and canempty[i - 1]

    for j in range(1, count + 1):
        length = clue[j - 1]
        for i in range(1, size + 1):
            ok = before[j][i - 1] and canempty[i - 1]
            if not ok:
                start = i - length
                if start >= 0 and fits(start, i):
                    if start == 0:
                        ok = before[j - 1][0]
                    else:
                        ok = canempty[start - 1] and before[j - 1][start - 1]
            before[j][i] = ok

    # after[j][i]: the blocks from the j-th on (counting from 1) fit in the cells from i
    after = [[False] * (size + 2) for _ in range(count + 2)]
    after[count + 1][size] = True
    for i in range(size - 1, -1, -1):
        after[count + 1][i] = after[count + 1][i + 1] and canempty[i]

    for j in range(count, 0, -1):
        length = clue[j - 1]
        for i in range(size - 1, -1, -1):
            ok = canempty[i] and after[j][i + 1]
            if not ok:
                end = i + length
                if end <= size and fits(i, end):
                    if end == size:
                        ok = after[j + 1][size]
                    else:
                        ok = canempty[end] and after[j + 1][end + 1]
            after[j][i] = ok

    if not before[count][size]:
        linecache[key] = None
        return None

    willfill = [False] * size
    willempty = [False] * size

    for j in range(1, count + 1):
        length = clue[j - 1]
        for start in range(0, size - length + 1):
            end = start + length
            if not fits(start, end):
                continue

            if start == 0:
                left = before[j - 1][0]
            else:
                left = canempty[start - 1] and before[j - 1][start - 1]
            if not left:
                continue

            if end == size:
                right = after[j + 1][size]
            else:
                right = canempty[end] and after[j + 1][end + 1]
            if not right:
                continue

            for i in range(start, end):
                willfill[i] = True

    for i in range(size):
        if not canempty[i]:
            continue
        for j in range(count + 1):
            if before[j][i] and after[j + 1][i + 1]:
                willempty[i] = True
                break

    res = []
    for i in range(size):
        if values[i] != 0:
            res.append(values[i])
        elif willfill[i] and not willempty[i]:
            res.append(1)
        elif willempty[i] and not willfill[i]:
            res.append(2)
        else:
            res.append(0)

    res = tuple(res)
    if len(linecache) > 200000:
        linecache.clear()
    linecache[key] = res
    return res

# A contradiction is a line where the blocks can't be placed
def getcontradiction():
    global lines
    global clues
    global grid

    for line in range(len(lines)):
        if solveline(tuple(grid[cell] for cell in lines[line]), clues[line]) is None:
            return True

    return False

# What a rule can tell about the cells of a line that are still unknown
# Returns the changes as a list of (cell, value)
def applylinerule(rule: str, line: int):
    global grid
    global lines
    global clues

    cells = lines[line]
    clue = clues[line]
    size = len(cells)
    values = [grid[cell] for cell in cells]

    if 0 not in values:
        return []

    changes = {}

    if rule == "e":
        if len(clue) == 0:
            for i in range(size):
                if values[i] == 0:
                    changes[cells[i]] = 2

    elif rule == "f":
        if clue and sum(clue) + len(clue) - 1 == size:
            res = solveline((0,) * size, clue)
            for i in range(size):
                if values[i] == 0 and res[i] != 0:
                    changes[cells[i]] = res[i]

    elif rule == "o":
        if clue:
            res = solveline((0,) * size, clue)
            for i in range(size):
                if values[i] == 0 and res[i] == 1:
                    changes[cells[i]] = 1

    elif rule == "m":
        if clue:
            longest = max(clue)
            i = 0
            while i < size:
                if values[i] != 1:
                    i += 1
                    continue

                j = i
                while j < size and values[j] == 1:
                    j += 1

                if j - i == longest:
                    if i > 0 and values[i - 1] == 0:
                        changes[cells[i - 1]] = 2
                    if j < size and values[j] == 0:
                        changes[cells[j]] = 2
                i = j

    elif rule == "g":
        if clue:
            shortest = min(clue)
            i = 0
            while i < size:
                if values[i] == 2:
                    i += 1
                    continue

                j = i
                while j < size and values[j] != 2:
                    j += 1

                if j - i < shortest and 1 not in values[i:j]:
                    for k in range(i, j):
                        if values[k] == 0:
                            changes[cells[k]] = 2
                i = j

    elif rule == "b":
        if clue:
            if values[0] == 1:
                for k in range(clue[0]):
                    if values[k] == 0:
                        changes[cells[k]] = 1
                if clue[0] < size and values[clue[0]] == 0:
                    changes[cells[clue[0]]] = 2

            if values[size - 1] == 1:
                for k in range(clue[-1]):
                    if values[size - 1 - k] == 0:
                        changes[cells[size - 1 - k]] = 1
                if clue[-1] < size and values[size - 1 - clue[-1]] == 0:
                    changes[cells[size - 1 - clue[-1]]] = 2

    elif rule == "l":
        res = solveline(tuple(values), clue)
        if res is not None:
            for i in range(size):
                if values[i] == 0 and res[i] != 0:
                    changes[cells[i]] = res[i]

    return list(changes.items())

# Does what a step from the output says to the current grid, finding the deductions
# for itself. This is what a person following the steps does
def applystep(step: str):
    global grid

    rule = step[0]
    args = step[2:-1].split(",")

    if rule == "s":
        cell = int(args[0])
        if grid[cell] != 0:
            return

        value = 1 if args[1] == "1" else 2

        savedgrid = grid.copy()
        grid[cell] = value

        found = getcontradiction()
        i = 2
        while not found and i < len(args):
            applystep(f"{args[i]}({args[i + 1]})")
            found = getcontradiction()
            i += 2

        grid[:] = savedgrid

        if found:
            grid[cell] = 3 - value

        return

    for (cell, value) in applylinerule(rule, getlinefromname(args[0])):
        grid[cell] = value

# Assumes a cell has a value and applies up to maxdepth rules
# Returns the rule strings, or None if no contradiction is found
# Modifies the grid, so the caller has to restore it
def findcontradiction(cell: int, value: int, subrules: str, maxdepth: int):
    global grid

    savedgrid = grid.copy()

    grid[cell] = value

    if getcontradiction():
        return []

    chain = []
    for _ in range(maxdepth):
        (success, step, changes) = applyrules(subrules)
        if not success:
            return None

        for (c, v) in changes:
            grid[c] = v
        chain.append(step)

        if getcontradiction():
            break
    else:
        return None

    # Rules that the contradiction doesn't need are left out
    def contradicts(trial):
        grid[:] = savedgrid
        grid[cell] = value

        if getcontradiction():
            return True

        for step in trial:
            applystep(step)
            if getcontradiction():
                return True

        return False

    for i in range(len(chain) - 1, -1, -1):
        trial = chain[:i] + chain[i + 1:]
        if contradicts(trial):
            chain = trial

    return chain

# Proof by contradiction: if assuming a cell is filled or empty leads to a contradiction
# using the other rules, the cell has to be the other one
# Short proofs are looked for first, and cells in the lines with the fewest unknown cells are tried first
def applysearch(rules: str):
    global grid
    global gridsize

    subrules = "ofblemg" if rules == "*" else rules.replace("s", "")

    savedgrid = grid.copy()
    rows = gridsize[0]
    cols = gridsize[1]

    unknown = [i for i in range(gridsize[2]) if grid[i] == 0]

    def score(cell):
        row = cell // cols
        col = cell % cols
        return sum(1 for c in lines[row] if grid[c] == 0) + sum(1 for c in lines[rows + col] if grid[c] == 0)

    unknown.sort(key=score)

    for maxdepth in range(maxsearchdepth + 1):
        for cell in unknown:
            for value in (1, 2):
                found = findcontradiction(cell, value, subrules, maxdepth)

                grid[:] = savedgrid

                if found is None:
                    continue

                stepstr = f"s({cell},{1 if value == 1 else 0}"
                for step in found:
                    stepstr += "," + step[0] + "," + step[2:-1]
                stepstr += ")"

                return (True, stepstr, [(cell, 3 - value)])

    return (False, "", [])


def applyrules(rules: str = "*"):
    global grid
    global lines

    # Prefer rules that place filled cells (o,f,b,l) before pure-empty ones (e,m,g).
    # Within a rule, prefer lines with fewer unknowns.
    # If a candidate only marks empties, keep looking for a fill-placing move
    # before accepting any pure-empty one. This prevents an l() that only empties
    # from being chosen when a fill-placing move exists elsewhere.
    def line_score(line):
        return sum(1 for c in lines[line] if grid[c] == 0)

    best_empty = None  # (score, ridx, rule, line, changes)

    for ridx, rule in enumerate("ofblemg"):
        if rules != "*" and rule not in rules:
            continue
        order = sorted(range(len(lines)), key=line_score)
        for line in order:
            changes = applylinerule(rule, line)
            if not changes:
                continue
            if any(v == 1 for _, v in changes):
                return (True, f"{rule}({getlinename(line)})", changes)
            score = line_score(line)
            if best_empty is None or score < best_empty[0] or (score == best_empty[0] and ridx < best_empty[1]):
                best_empty = (score, ridx, rule, line, changes)

    if best_empty is not None:
        _, _, rule, line, changes = best_empty
        return (True, f"{rule}({getlinename(line)})", changes)

    if rules == "*" or "s" in rules:
        return applysearch(rules)

    return (False, "", [])


# Unnecessary steps can be left over, for example when a column later works out the same
# cells that an earlier row step did, or when one step is a subset of what a later
# stronger step would do. Every step is tried without, starting from the last one;
# it is left out if the remaining steps, applied from the original start, still solve
# the grid. After removing, pure-empty steps (that only mark cells empty) are pushed
# as late as possible, so they appear just before the fill-placing steps that need them.
def trimsteps(steps: list, start: list):
    global grid

    solved = grid.copy()

    # Verify the original sequence solves when replayed
    grid[:] = start
    for step in steps:
        applystep(step)
    if not gridsolved():
        grid[:] = solved
        return steps

    keep = [True] * len(steps)

    # Stronger removal: a step is redundant if the *other* kept steps, applied from
    # the original start (in their relative order), still reach a solved grid.
    # Testing from the global start (instead of the pre-step state) also drops
    # steps whose effects are fully covered by later, stronger rules.
    for i in range(len(steps) - 1, -1, -1):
        keep[i] = False

        grid[:] = start
        for j in range(len(steps)):
            if keep[j]:
                applystep(steps[j])

        if not gridsolved():
            keep[i] = True

    trimmed = [steps[i] for i in range(len(steps)) if keep[i]]

    # --- Phase 1: prefer fill-placing steps whenever they can fire ---
    def step_changes(step):
        saved = grid.copy()
        applystep(step)
        changes = [(i, grid[i]) for i in range(len(grid)) if grid[i] != saved[i]]
        grid[:] = saved
        return changes

    def is_pure_empty(step):
        ch = step_changes(step)
        return bool(ch) and all(v == 2 for _, v in ch)

    grid[:] = start
    remaining = list(trimmed)
    reordered = []
    while remaining:
        candidates = []
        for s in remaining:
            ch = step_changes(s)
            if ch:
                pure_empty = all(v == 2 for _, v in ch)
                candidates.append((s, pure_empty))
        if not candidates:
            reordered.extend(remaining)
            break
        preferred = [c for c in candidates if not c[1]]
        chosen = (preferred if preferred else candidates)[0][0]
        applystep(chosen)
        reordered.append(chosen)
        remaining.remove(chosen)

    if not gridsolved():
        grid[:] = solved
        return trimmed

    # --- Phase 2: slide pure-empty steps as far right as possible ---
    # Classify each step as pure-empty using the changes it made while
    # replaying the reordered sequence (grid is solved at this point).
    def sequence_solves(seq):
        grid[:] = start
        for st in seq:
            applystep(st)
        return gridsolved()

    pure_flags = []
    grid[:] = start
    for st in reordered:
        saved = grid.copy()
        applystep(st)
        ch = [(i, grid[i]) for i in range(len(grid)) if grid[i] != saved[i]]
        pure_flags.append(bool(ch) and all(v == 2 for _, v in ch))

    i = 0
    while i < len(reordered):
        if not pure_flags[i]:
            i += 1
            continue
        # Try to push this pure-empty as far right as possible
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

    # Final safety
    if not sequence_solves(reordered):
        grid[:] = solved
        return trimmed

    grid[:] = solved
    return reordered

def emit(text: str, outputfile: str):
    if outputfile == "":
        print(text)
    else:
        with open(outputfile, "a") as file:
            file.write(text + "\n")

def solvegrid(output: bool = False, outputargs = ["", False, False, False, False, "*", ""]):
    global grid
    global gridsize
    global gridline

    grid[:] = [0] * gridsize[2]
    start = grid.copy()
    steps = []

    def fail():
        if outputargs[3]:
            if outputargs[4]:
                print("Failed to solve nonogram:\n" + getgridstr(start, True))
            else:
                print("Failed to solve nonogram:", gridline)
        return 1

    while not gridsolved():
        (success, dostep, changes) = applyrules(outputargs[5])

        if not success:
            return fail()

        for (cell, value) in changes:
            grid[cell] = value

        steps.append(dostep)

    if not verifysolution(grid):
        print("ERROR")
        exit(1)

    steps = trimsteps(steps, start)

    if not filtergrid(outputargs[6], steps, start, gridsize):
        return grid

    if output:
        formatted = outputargs[4]
        text = ""

        if outputargs[2]:
            text += (getgridstr(start, True) if formatted else gridline) + ("\n" if formatted else " ")

        text += getgridstr(grid, formatted)

        if outputargs[1]:
            for step in steps:
                text += ("\n" if formatted else " ") + step

        emit(text, outputargs[0])

    return grid

def main():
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

            solutionfilter = args[i + 1]
            skipnext = True
        else:
            mainarg = arg.rstrip()
            break


    if allowedrules == allrules:
        allowedrules = "*"


    if os.path.isfile(mainarg):
        with open(mainarg, "r") as file:
            for line in file:
                if line.strip() == "":
                    continue

                if not setgrid(line.rstrip()) or not validategrid(False):
                    continue

                solvegrid(True, [outputfile, outputsteps, outputstart, False, formatboards, allowedrules, solutionfilter])

    else:
        if not setgrid(mainarg) or not validategrid(True):
            print("Couldn't parse ", mainarg)
            print("Invalid filename or grid")
            return 1

        solvegrid(True, [outputfile, outputsteps, outputstart, True, formatboards, allowedrules, solutionfilter])

    return 0


if __name__ == "__main__":
    sys.exit(main())