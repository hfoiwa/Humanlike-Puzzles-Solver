import sys
import os
from itertools import combinations


#rows, columns, and total size
gridsize = [0, 0, 0]
# Each cell is "0" if it's open, "1" for a queen and "2" for a cell that can't have a queen
grid = []
# The region of each cell
cellgroups = []
# The cells of each unit, the rows followed by the columns followed by the regions
# Every unit needs exactly one queen
unitcells = []
# The row, column and region unit of each cell
cellunits = []
# The cells a queen would take away from each cell: the units it is in, and the cells touching it
cellattacks = []

allrules = "obcns"

# Maximum amount of rules the s-rule may apply after its assumption
maxsearchdepth = 3

# Largest amount of units the b and n rules look at together
maxsubsetsize = 4


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A grid is given by a number (the amount of rows and columns of the board),")
    print("followed by the region of each cell, numbered from 1 up to the board size")
    print("Numbers are delimited by spaces")
    print("A file consists of lines of grids")
    print("")
    print("-h --help             Print this message")
    print("--output <file>       Outputs to file")
    print("--steps               Output steps along with solution")
    print("--start               Output starting grid along with solution")
    print("--format              Print queens boards in a human-readable format")
    print("--allow <rulestr>     Only allow these rules to be used")
    print("--disallow <rulestr>  Don't allow these rules to be used")
    print("--rules               Print the rules used in --steps")
    print("--filter <filter>     Filter out certain boards")
    print("")
    print("The solution is the board with a 1 in each cell that has a queen")
    print("")
    print("A filter is a comma-separated list of expressions")
    print("For example 'steps<=50' filters out solutions which")
    print("take more than 50 steps")
    print("Filters support the following variables:")
    print("xsize                Board column count")
    print("ysize                Board row count")
    print("size                 Board size")
    print("steps                The total amount of steps")
    print("rules                The amount of unique rules used")
    print("numx                 The amount of times rule 'x' was used")

    return 0

def printrules():
    print("Rules are of form rule(args)")
    print("Cells are numbered from 0 in reading order")
    print("Units are rows, columns and regions, which all need exactly one queen")
    print("With 8 rows, units 0 to 7 are the rows, 8 to 15 the columns and 16 to 23 the regions")
    print("")
    print("o(u,x)       The only cell left in unit u for its queen is x")
    print("b(u,v)       All the cells left in unit u are also in unit v, so the rest of v has no queen")
    # For example the cells left in 2 regions are all in the same 2 rows, so the queens
    # of those rows are in those regions, and the rest of those 2 rows has no queens
    print("n(u1,...,uk,v1,...,vk) The cells left in units u1,...,uk are all in units v1,...,vk,")
    print("             so the queens of v1,...,vk are the ones of u1,...,uk, and the other cells")
    print("             of v1,...,vk have no queen")
    print("c(u,x1,...,xn) A queen in any of these cells would leave unit u without a cell for its queen")

    # For example s(5,1,o,14,2,b,6,9) means 5 can't have a queen (1), because then
    # o(14,2) followed by b(6,9) leaves a contradiction
    print("s(x,y,r1,...,rn) Cell x can't have y (1 for a queen, 0 for no queen), because assuming it")
    print("                 and then applying the rules r1,...,rn creates a contradiction")

def setgrid(gridstr: str):
    global grid
    global gridsize
    global cellgroups
    global unitcells
    global cellunits
    global cellattacks

    grid.clear()
    cellgroups.clear()
    unitcells.clear()
    cellunits.clear()
    cellattacks.clear()
    gridsize[0] = 0
    gridsize[1] = 0
    gridsize[2] = 0

    gridlist = gridstr.split()
    if len(gridlist) < 1 or not gridlist[0].isdigit():
        return

    size = int(gridlist[0])
    gridsize[0] = size
    gridsize[1] = size
    gridsize[2] = size * size

    for token in gridlist[1:gridsize[2] + 1]:
        cellgroups.append(int(token) - 1 if token.isdigit() else -1)

    if len(cellgroups) != gridsize[2] or any(group < 0 or group >= size for group in cellgroups):
        return

    grid.extend(["0"] * gridsize[2])

    unitcells.extend([] for _ in range(size * 3))
    for cell in range(gridsize[2]):
        cellunits.append([cell // size, size + cell % size, size * 2 + cellgroups[cell]])
        for unit in cellunits[cell]:
            unitcells[unit].append(cell)

    for cell in range(gridsize[2]):
        attacks = set()
        for unit in cellunits[cell]:
            attacks.update(unitcells[unit])
        for neighbor in getcellneighbors(cell):
            attacks.add(neighbor)
        attacks.discard(cell)
        cellattacks.append(attacks)

def validategrid(printerr: bool = True):
    global grid
    global gridsize
    global cellgroups
    global unitcells

    if len(gridsize) != 3 or gridsize[0] <= 0:
        if printerr:
            print("Invalid grid: dimensions must be positive")
        return False

    if len(cellgroups) != gridsize[2]:
        if printerr:
            print("Invalid grid: region data is incorrect size")
        return False

    for group in cellgroups:
        if group < 0 or group >= gridsize[0]:
            if printerr:
                print("Invalid grid: regions must be numbers from 1 to", gridsize[0])
            return False

    for region in range(gridsize[0]):
        if not unitcells[gridsize[0] * 2 + region]:
            if printerr:
                print("Invalid grid: region", region + 1, "has no cells, a board needs", gridsize[0], "regions")
            return False

    return True

def verifysolution(grid):
    global gridsize
    global unitcells
    global cellattacks

    for unit in range(len(unitcells)):
        if sum(1 for cell in unitcells[unit] if grid[cell] == "1") != 1:
            return False

    for cell in range(gridsize[2]):
        if grid[cell] == "1":
            for other in cellattacks[cell]:
                if grid[other] == "1":
                    return False

    return True

def filtergrid(filter: str, steps: list, start: list, gridsize: list):
    translation = str.maketrans("", "", " \t\n\r")
    filter = filter.translate(translation)

    if filter == "":
        return True

    variables = {"xsize" : gridsize[1], "ysize" : gridsize[0], "size" : gridsize[2], "steps" : len(steps), "rules" : 0}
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

# The board as a puzzle: the size and the region of each cell
def getpuzzlestr(formatted = False):
    global gridsize
    global cellgroups

    s = ""
    if not formatted:
        s = f"{gridsize[0]}"
        for group in cellgroups:
            s = s + " " + str(group + 1)

    else:
        s = f"{gridsize[0]}\n"
        width = len(str(gridsize[0]))
        for i in range(len(cellgroups)):
            s = s + f" {str(cellgroups[i] + 1).rjust(width)} "
            if i%(gridsize[1]) == (gridsize[1] - 1):
                s = s + "\n"

    return s

# The solution: a 1 in the cells with a queen and a 0 in the rest
def getgridstr(grid, formatted = False):
    global gridsize

    cells = ["1" if cell == "1" else "0" for cell in grid]

    s = ""
    if not formatted:
        s = " ".join(cells)

    else:
        for i in range(len(cells)):
            s = s + f" {cells[i]} "
            if i%(gridsize[1]) == (gridsize[1] - 1):
                s = s + "\n"

    return s

def gridsolved():
    global grid
    global gridsize

    return sum(1 for cell in grid if cell == "1") == gridsize[0]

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

# Places a queen, which means none of the cells it attacks can have one
def placequeen(cell: int):
    global grid
    global cellattacks

    grid[cell] = "1"
    for other in cellattacks[cell]:
        if grid[other] == "0":
            grid[other] = "2"

# Whether a unit already has its queen
def unithasqueen(unit: int):
    global grid
    global unitcells

    return any(grid[cell] == "1" for cell in unitcells[unit])

# The cells of a unit that could still have its queen
def getopencells(unit: int):
    global grid
    global unitcells

    return [cell for cell in unitcells[unit] if grid[cell] == "0"]

# A contradiction is a unit without a queen and without any cell left for one
# Returns the cells without queens that prove it, or None if there is no contradiction
def getcontradiction():
    global grid
    global unitcells

    for unit in range(len(unitcells)):
        if not unithasqueen(unit) and not getopencells(unit):
            return set(unitcells[unit])

    return None

# Whether a cell is already known to have no queen just because of the placed queens
def isruledoutbygrid(cell: int):
    global grid
    global cellattacks

    return any(grid[other] == "1" for other in cellattacks[cell])

# Applies changes from a rule, which are (cell, "1" for a queen or "2" for no queen)
# Returns (True, set()) or, if a change turns out to be impossible,
# (False, the cells without queens that prove it)
def applychanges(changes):
    global grid

    for (cell, state) in changes:
        if state == "1":
            if grid[cell] == "1":
                continue
            if grid[cell] != "0":
                return (False, {cell})

            placequeen(cell)
        else:
            if grid[cell] == "1":
                return (False, set())
            if grid[cell] == "0":
                grid[cell] = "2"

    return (True, set())

# Rules are generators giving every way they apply as
# (step string, changes, the cells without queens the step relies on)
# Only the first one is used when solving

# A unit with only one cell left
def findo(rules: str):
    global grid
    global unitcells

    for unit in range(len(unitcells)):
        if unithasqueen(unit):
            continue

        opencells = getopencells(unit)
        if len(opencells) == 1:
            premises = {cell for cell in unitcells[unit] if grid[cell] == "2"}
            yield (f"o({unit},{opencells[0]})", [(opencells[0], "1")], premises)

# Some units have all of their cells left in the same amount of other units
# Those other units get their queens from the first ones, so nothing else in them has one
# Returns (units, other units, cells to rule out, cells without queens relied on) for each
def getsubsetmatches(size: int):
    global grid
    global gridsize
    global unitcells
    global cellunits

    side = gridsize[0]

    # The units of one kind (rows, columns or regions) that still need a queen
    for first in range(3):
        units = [unit for unit in range(first * side, (first + 1) * side) if not unithasqueen(unit)]
        opencells = {unit: getopencells(unit) for unit in units}

        for second in range(3):
            if first == second:
                continue

            for subset in combinations(units, size):
                cells = set()
                for unit in subset:
                    cells.update(opencells[unit])

                others = sorted({cellunits[cell][second] for cell in cells})
                if len(others) != size:
                    continue

                inside = set(subset)
                ruledout = sorted(cell for other in others for cell in unitcells[other]
                                  if grid[cell] == "0" and cellunits[cell][first] not in inside)

                if ruledout:
                    premises = {cell for unit in subset for cell in unitcells[unit] if grid[cell] == "2"}
                    yield (subset, others, ruledout, premises)

# One unit has all of its cells left in another one
def findb(rules: str):
    for (units, others, ruledout, premises) in getsubsetmatches(1):
        yield (f"b({units[0]},{others[0]})", [(cell, "2") for cell in ruledout], premises)

# A queen in these cells would leave a unit without any cells for its queen
def findc(rules: str):
    global grid
    global unitcells
    global cellattacks

    for unit in range(len(unitcells)):
        if unithasqueen(unit):
            continue

        opencells = getopencells(unit)
        if not opencells:
            continue

        needed = set(opencells)
        blocked = [cell for cell in range(gridsize[2]) if grid[cell] == "0" and cell not in needed
                   and needed <= cellattacks[cell]]

        if blocked:
            cellstr = ",".join(str(cell) for cell in blocked)
            premises = {cell for cell in unitcells[unit] if grid[cell] == "2"}
            yield (f"c({unit},{cellstr})", [(cell, "2") for cell in blocked], premises)

# Several units have all of their cells left in the same amount of other units
def findn(rules: str):
    global gridsize

    for size in range(2, min(maxsubsetsize, gridsize[0] - 1) + 1):
        for (units, others, ruledout, premises) in getsubsetmatches(size):
            unitstr = ",".join(str(unit) for unit in list(units) + list(others))
            yield (f"n({unitstr})", [(cell, "2") for cell in ruledout], premises)

# Assumes a cell has a state and applies up to maxsearchdepth rules
# Returns (rule strings, the cells without queens the contradiction relies on that were
# already known before the assumption) or None if no contradiction is found
# Modifies the grid, so the caller has to restore it
def findcontradiction(cell: int, assumed: str, subrules: str, basegrid: list):
    global grid

    def external(facts):
        return {other for other in facts if basegrid[other] == "2"}

    if assumed == "1":
        placequeen(cell)
    else:
        grid[cell] = "2"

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

# Proof by contradiction: if assuming a cell has a queen (or has none) leads to a
# contradiction using the other rules, it has to be the other way around
# Cells in the units with the fewest cells left are tried first
def finds(rules: str):
    global grid
    global gridsize
    global cellunits

    subrules = "obcn" if rules == "*" else rules.replace("s", "")

    savedgrid = grid.copy()

    opencounts = [sum(1 for cell in unitcells[unit] if savedgrid[cell] == "0") for unit in range(len(unitcells))]

    cells = [cell for cell in range(gridsize[2]) if savedgrid[cell] == "0"]
    cells.sort(key=lambda cell: min(opencounts[unit] for unit in cellunits[cell]))

    for cell in cells:
        for assumed in ("1", "2"):
            found = findcontradiction(cell, assumed, subrules, savedgrid)

            grid[:] = savedgrid

            if found is None:
                continue

            (steps, premises) = found

            stepstr = f"s({cell},{'1' if assumed == '1' else '0'}"
            for step in steps:
                stepstr += "," + step[0] + "," + step[2:-1]
            stepstr += ")"

            yield (stepstr, [(cell, "2" if assumed == "1" else "1")], premises)
            return

rulefinders = {"o": findo, "b": findb, "c": findc, "n": findn, "s": finds}

# Every way the allowed rules apply, one rule after the other
def getrulematches(rules: str = "*"):
    for rule in allrules:
        if rules == "*" or rule in rules:
            for match in rulefinders[rule](rules):
                yield match

# Returns (whether a rule applied, the step, the changes, the cells without queens the step relies on)
def applyrules(rules: str = "*"):
    for (step, changes, premises) in getrulematches(rules):
        return (True, step, changes, premises)

    return (False, "", [], set())



# Replay a single step against the current grid (for trimming / reordering).
# Re-derives the changes from the step string and the current board state.
def applystep(step: str):
    global grid

    if not step or len(step) < 3 or step[1] != "(" or step[-1] != ")":
        return

    rule = step[0]
    args = step[2:-1].split(",") if step[2:-1] else []

    if rule == "o":
        if len(args) < 2:
            return
        cell = int(args[1])
        if grid[cell] == "0":
            placequeen(cell)
    elif rule == "b":
        if len(args) < 2:
            return
        u, v = int(args[0]), int(args[1])
        for (units, others, ruledout, _) in getsubsetmatches(1):
            if list(units)[0] == u and list(others)[0] == v:
                for cell in ruledout:
                    if grid[cell] == "0":
                        grid[cell] = "2"
                break
    elif rule == "n":
        if len(args) < 2:
            return
        nums = [int(a) for a in args]
        k = len(nums) // 2
        if k == 0:
            return
        uset = set(nums[:k])
        vset = set(nums[k:])
        for (units, others, ruledout, _) in getsubsetmatches(k):
            if set(units) == uset and set(others) == vset:
                for cell in ruledout:
                    if grid[cell] == "0":
                        grid[cell] = "2"
                break
    elif rule == "c":
        if len(args) < 2:
            return
        blocked = [int(a) for a in args[1:]]
        for cell in blocked:
            if grid[cell] == "0":
                grid[cell] = "2"
    elif rule == "s":
        # s(cell, assumed, ...) — when replaying in order the prior steps have
        # already established the board state, so only apply the conclusion.
        # Replaying the internal chain is unreliable because n/c have variable arity
        # and the encoding loses argument boundaries.
        if len(args) < 2:
            return
        cell = int(args[0])
        if grid[cell] != "0":
            return
        assumed_is_queen = args[1] == "1"
        if assumed_is_queen:
            # assumed queen led to contradiction -> no queen here
            grid[cell] = "2"
        else:
            # assumed empty led to contradiction -> must place queen
            placequeen(cell)


def trimsteps(steps: list, start: list):
    """Remove redundant steps and push pure rule-out steps as late as possible."""
    global grid

    solved = grid.copy()

    def sequence_solves(seq):
        grid[:] = start
        for st in seq:
            applystep(st)
        return gridsolved() and verifysolution(grid)

    # Verify original sequence
    if not sequence_solves(steps):
        grid[:] = solved
        return steps

    # Stronger removal: drop a step if the others still solve from the start
    keep = [True] * len(steps)
    for i in range(len(steps) - 1, -1, -1):
        keep[i] = False
        trial = [steps[j] for j in range(len(steps)) if keep[j]]
        if not sequence_solves(trial):
            keep[i] = True
    trimmed = [steps[i] for i in range(len(steps)) if keep[i]]

    # Classify pure rule-out vs queen-placing by replaying
    def step_places_queen(step):
        saved = grid.copy()
        before_queens = sum(1 for c in grid if c == "1")
        applystep(step)
        after_queens = sum(1 for c in grid if c == "1")
        grid[:] = saved
        return after_queens > before_queens

    # Phase 1: prefer queen-placing steps when both are applicable
    grid[:] = start
    remaining = list(trimmed)
    reordered = []
    while remaining:
        candidates = []
        for s in remaining:
            saved = grid.copy()
            before = grid.copy()
            applystep(s)
            changed = grid != before
            places = sum(1 for c in grid if c == "1") > sum(1 for c in before if c == "1")
            grid[:] = saved
            if changed:
                candidates.append((s, not places))  # True = pure rule-out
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

    # Phase 2: slide pure rule-out steps as far right as possible
    pure_flags = []
    grid[:] = start
    for st in reordered:
        before_q = sum(1 for c in grid if c == "1")
        applystep(st)
        after_q = sum(1 for c in grid if c == "1")
        pure_flags.append(after_q == before_q)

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

    # Steps that only ruled out queens are kept here until a step that
    # places a queen needs them, so unnecessary steps never end up in the output
    # Each step is stored as (step string, cells without queens it relies on)
    allsteps = []
    pending = []
    # Ids of the steps that are kept, the final steps are these in the order they were found
    kept = []
    # The step that ruled out a queen in each cell
    ruledoutby = {}

    while not gridsolved():
        (success, dostep, changes, premises) = applyrules(outputargs[5])

        if not success:
            if outputargs[3]:
                print("Failed to solve queens:", ("\n" if outputargs[4] else " "), getpuzzlestr(outputargs[4]), sep="")
            return 1

        # Cells already ruled out by placed queens don't depend on any earlier step
        premises = {cell for cell in premises if not isruledoutbygrid(cell)}

        beforegrid = grid.copy()

        (ok, _) = applychanges(changes)
        if not ok:
            if outputargs[3]:
                print("Failed to solve queens:", ("\n" if outputargs[4] else " "), getpuzzlestr(outputargs[4]), sep="")
            return 1

        stepid = len(allsteps)
        allsteps.append((dostep, premises))

        for cell in range(gridsize[2]):
            if beforegrid[cell] == "0" and grid[cell] == "2":
                ruledoutby[cell] = stepid

        if not any(change[1] == "1" for change in changes):
            pending.append(stepid)
            continue

        # This step placed a queen, so find the pending steps it depends on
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
            print("Failed to solve queens:", ("\n" if outputargs[4] else " "), getpuzzlestr(outputargs[4]), sep="")
        return 1

    if not filtergrid(outputargs[6], steps, start, gridsize):
        return grid

    if output:
        if outputargs[0] == "":
            if outputargs[2]:
                print(getpuzzlestr(outputargs[4]) + (" " if not outputargs[4] else "\n"), end="")

            print(getgridstr(grid, outputargs[4]), end="")

            if outputargs[1]:
                for step in steps:
                    print((" " if not outputargs[4] else "\n") + step, end="")
            print("")
        else:
            with open(outputargs[0], "a") as file:
                if outputargs[2]:
                    file.write(getpuzzlestr(outputargs[4]) + (" " if not outputargs[4] else "\n"))

                file.write(getgridstr(grid, outputargs[4]))

                if outputargs[1]:
                    for step in steps:
                        file.write((" " if not outputargs[4] else "\n") + step)
                file.write("\n")

    return grid

if __name__ == "__main__":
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
    sys.exit(main())