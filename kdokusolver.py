import sys
import os
from itertools import combinations


#rows, columns, and total size (a K-doku board is always square)
gridsize = [0, 0, 0]
grid = []
validdigs = []
cellgroups = []
groupcells = []
groupops = []
grouptargets = []
grouptuples = []
# Cells of each row (first gridsize[0] lines) and then each column
lines = []
# Cells sharing a row or a column with each cell
peers = []
gridline = ""
# Remembers the digit combinations of cages for the candidates they were found for
cagecache = {}

allrules = "orcmbnps"

# Biggest group of cells the n and p rules look at
maxsubsetsize = 4

# Maximum amount of rules the s-rule may apply after its assumption
# Shorter chains are always tried first
maxsearchdepth = 3


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A grid is given by one number (board side length), followed by the region")
    print("number (1, 2, ...) of each cell, followed by one clue for each region")
    print("A clue is a target number followed by an operation: + - x / =")
    print("Numbers are delimited by spaces, anything after the clues is ignored")
    print("A file consists of lines of grids")
    print("")
    print("For example, a 3x3 board with 3 regions:")
    print("3 1 2 2 1 1 3 1 3 3 18x 1- 2x")
    print("")
    print("-h --help             Print this message")
    print("--output <file>       Outputs to file")
    print("--steps               Output steps along with solution")
    print("--start               Output starting grid along with solution")
    print("--format              Print K-doku boards in a human-readable format")
    print("--allow <rulestr>     Only allow these rules to be used")
    print("--disallow <rulestr>  Don't allow these rules to be used")
    print("--rules               Print the rules used in --steps")
    print("--filter <filter>     Filter out certain K-doku boards")
    print("")
    print("A filter is a comma-separated list of expressions")
    print("For example 'steps<=50' filters out solutions which")
    print("take more than 50 steps")
    print("Filters support the following variables:")
    print("xsize                Board column count")
    print("ysize                Board row count")
    print("size                 Board size")
    print("cages                The amount of regions")
    print("startdigs            The amount of starting digits (regions of one cell)")
    print("steps                The total amount of steps")
    print("rules                The amount of unique rules used")
    print("numx                 The amount of times rule 'x' was used")

    return 0

def printrules():
    print("Cells are numbered from 0 in reading order, a cage is given by its first cell")
    print("Rules are of form rule(args)")
    print("")
    print("o(x,y)       Only possible digit at x is y")
    print("r(x,y)       Only possible place for y in its row or column is x")
    print("c(x)         The digit combinations that fit the clue of the cage")
    print("             containing x rule out some digits in the cage")
    print("m(d,x1,...,xn) A row or column can only get d in the cage containing these cells,")
    print("             so the cage must have a d in one of them")
    print("b(d,x1,...,xn) The cage must have d in one of these cells, which share a row or")
    print("             column, so no other cell in that row or column has d")
    # For example cells [2, 3], [2, 3] means no other 2 or 3 in the line,
    # This also extends to just where n cells have non-zero subset of the same n digits
    print("n(x1,...,xn) These cells in a row or column all have only the same n possible digits")
    print("p(x1,...,xn) These cells in a row or column must all have the same set of digits")

    # For example s(5,3,o,14,2,r,6,1) means 3 can't be in cell 5, because then
    # o(14,2) followed by r(6,1) leaves a contradiction
    print("s(x,y,r1,...,rn) Digit y can't be in cell x, because assuming it and then applying")
    print("                 the rules r1,...,rn creates a contradiction")

def getcellrow(cell: int):
    global gridsize

    return cell//(gridsize[1])

def getcellcol(cell: int):
    global gridsize

    return cell%(gridsize[1])

def getcellgroup(cell: int):

    return cellgroups[cell]

def getgroupcells(group: int):
    global groupcells

    return groupcells[group]

def getfulldigs():
    global gridsize

    return "123456789"[:gridsize[0]]

def parseclue(token: str):
    token = token.lower().replace("*", "x")

    op = "="
    if token != "" and token[-1] in "+-x/=":
        op = token[-1]
        token = token[:-1]

    if not token.isdigit():
        return None

    return (op, int(token))

def setlines():
    global gridsize
    global lines
    global peers

    size = gridsize[0]

    lines.clear()
    for i in range(size):
        lines.append([i * size + j for j in range(size)])
    for i in range(size):
        lines.append([j * size + i for j in range(size)])

    peers.clear()
    for cell in range(gridsize[2]):
        row = getcellrow(cell)
        col = getcellcol(cell)
        peers.append([row * size + j for j in range(size) if j != col] +
                     [j * size + col for j in range(size) if j != row])

# Returns False if the grid can't even be parsed
def setgrid(gridstr: str):
    global grid
    global gridsize
    global cellgroups
    global groupcells
    global groupops
    global grouptargets
    global grouptuples
    global gridline

    grid.clear()
    cellgroups.clear()
    groupcells.clear()
    groupops.clear()
    grouptargets.clear()
    grouptuples.clear()
    gridsize[0] = gridsize[1] = gridsize[2] = 0
    gridline = ""

    gridlist = gridstr.split()
    if len(gridlist) == 0 or not gridlist[0].isdigit():
        return False

    size = int(gridlist[0])
    if size <= 0 or len(gridlist) < 1 + size * size:
        return False

    gridsize[0] = size
    gridsize[1] = size
    gridsize[2] = size * size

    for i in range(1, gridsize[2] + 1):
        if not gridlist[i].isdigit() or int(gridlist[i]) < 1:
            return False

        region = int(gridlist[i]) - 1
        cellgroups.append(region)
        while len(groupcells) <= region:
            groupcells.append([])
        groupcells[region].append(i - 1)

    clues = gridlist[gridsize[2] + 1:]
    if len(clues) < len(groupcells):
        return False

    for i in range(len(groupcells)):
        clue = parseclue(clues[i])
        if clue is None:
            return False

        groupops.append(clue[0])
        grouptargets.append(clue[1])

    gridline = " ".join(gridlist[:gridsize[2] + 1 + len(groupcells)])
    grid.extend(["0"] * gridsize[2])

    if size <= 9:
        setlines()

    return True

def validategrid(printerr: bool = True):
    global grid
    global gridsize
    global cellgroups
    global groupcells
    global groupops
    global grouptargets

    if gridsize[0] <= 0 or gridsize[0] > 9:
        if printerr:
            print("Invalid grid: board size must be between 1 and 9")
        return False

    if len(cellgroups) != gridsize[2]:
        if printerr:
            print("Invalid grid: region data is incorrect size")
        return False

    for region in range(len(groupcells)):
        if len(groupcells[region]) == 0:
            if printerr:
                print("Invalid grid: region", region + 1, "has no cells")
            return False

    if len(groupops) != len(groupcells) or len(grouptargets) != len(groupcells):
        if printerr:
            print("Invalid grid: wrong amount of clues")
        return False

    for region in range(len(groupcells)):
        if groupops[region] == "=" and len(groupcells[region]) != 1:
            if printerr:
                print("Invalid grid: region", region + 1, "has more than one cell but no operation")
            return False

    return True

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

# All digit assignments (as tuples of digit characters) for a region that give its target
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
                res.append(tuple(str(dig) for dig in cur))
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

def buildalltuples():
    global groupcells
    global grouptuples

    grouptuples.clear()
    for group in range(len(groupcells)):
        grouptuples.append(buildtuples(group))

def verifysolution(vals: list):
    global gridsize
    global groupcells
    global groupops
    global grouptargets

    size = gridsize[0]

    for cell in range(gridsize[2]):
        if vals[cell] == "0":
            return False

    for line in lines:
        if sorted(vals[cell] for cell in line) != [str(dig) for dig in range(1, size + 1)]:
            return False

    for group in range(len(groupcells)):
        digs = [int(vals[cell]) for cell in groupcells[group]]
        if evaluate(groupops[group], digs) != grouptargets[group]:
            return False

    return True

def filtergrid(filter: str, steps: list, start: list, gridsize: list):
    translation = str.maketrans("", "", " \t\n\r")
    filter = filter.translate(translation)

    if filter == "":
        return True

    variables = {"xsize" : gridsize[1], "ysize" : gridsize[0], "size" : gridsize[2], "cages" : len(groupcells), "startdigs" : 0, "steps" : len(steps), "rules" : 0}
    for rule in allrules:
        variables["num" + rule] = 0

    for step in steps:
        key = "num" + step[0]
        variables[key] += 1
        if variables[key] == 1:
            variables["rules"] += 1

    for startdig in start:
        if startdig != "0":
            variables["startdigs"] += 1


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

def getclue(group: int):
    global groupops
    global grouptargets

    if groupops[group] == "=":
        return str(grouptargets[group])
    return str(grouptargets[group]) + groupops[group]

# Prints the board, with the regions outlined and each clue in the first cell of its region
# when formatted, 0s are printed as dots
def getgridstr(grid, formatted = False):
    global gridsize
    global cellgroups
    global groupcells

    if not formatted:
        return " ".join(str(dig) for dig in grid)

    size = gridsize[0]
    width = 6

    def hline(row):
        s = "+"
        for col in range(size):
            above = cellgroups[(row - 1) * size + col] if row > 0 else -1
            below = cellgroups[row * size + col] if row < size else -1
            s += (" " * width if above == below else "-" * width) + "+"
        return s

    res = []
    for row in range(size):
        res.append(hline(row))

        top = "|"
        mid = "|"
        for col in range(size):
            cell = row * size + col
            group = cellgroups[cell]

            clue = getclue(group) if groupcells[group][0] == cell else ""
            dig = str(grid[cell]) if str(grid[cell]) != "0" else "."
            wall = "|" if col == size - 1 or cellgroups[cell + 1] != group else " "

            top += (" " + clue).ljust(width) + wall
            mid += dig.center(width) + wall

        res.append(top)
        res.append(mid)

    res.append(hline(size))

    return "\n".join(res)

def gridsolved():
    return not ("0" in grid)

def findpossibledigincells(cells, dig: str):
    global validdigs

    for i in cells:
        if dig in validdigs[i]:
            return i

    return -1

def strhaschars(checkstr: str, chars: str):
    res = ""
    charslen = len(chars)

    for i in range(charslen):
        if chars[i] in checkstr:
            res = res + chars[i]

    return (len(res) != 0, res)

# The digits that are not placed in a row or column yet
def getlineremdigs(line: int):
    global grid
    global lines

    placed = {grid[cell] for cell in lines[line]}
    return "".join(dig for dig in getfulldigs() if dig not in placed)

# Resets validdigs
def resetgridparams():
    global grid
    global gridsize
    global validdigs

    validdigs.clear()
    for i in range(gridsize[2]):
        validdigs.append(getfulldigs())

    for i in range(gridsize[2]):
        c = grid[i]
        if c != "0":
            updategridparams(i)

def updategridparams(i: int):
    global grid
    global validdigs
    global peers

    c = grid[i]
    if c != "0":
        validdigs[i] = c

        for celli in peers[i]:
            validdigs[celli] = validdigs[celli].replace(c, "")

# The digit combinations a cage can still have, remembered for the candidates they were found for
# A combination is dead if it needs a digit that was ruled out in one of the cells
def getalive(group: int):
    global validdigs
    global groupcells
    global grouptuples
    global cagecache

    cells = groupcells[group]
    digs = [validdigs[cell] for cell in cells]
    key = (group, tuple(digs))

    alive = cagecache.get(key)
    if alive is None:
        alive = [tup for tup in grouptuples[group]
                 if all(dig in valid for (dig, valid) in zip(tup, digs))]

        if len(cagecache) > 200000:
            cagecache.clear()
        cagecache[key] = alive

    return alive

# Whether a cage still has a digit combination, stops at the first one found
def cagehasalive(group: int):
    global validdigs
    global groupcells
    global grouptuples

    digs = [validdigs[cell] for cell in groupcells[group]]
    for tup in grouptuples[group]:
        if all(dig in valid for (dig, valid) in zip(tup, digs)):
            return True

    return False

# The combinations of a cage that are not possible, as [(combination, the elimination (cell, digit)
# that kills it, None if it is only killed by the requirement)]
# required is optionally (cells, digit): combinations which have no digit in those cells are dead too
def getdead(group: int, required = None):
    global validdigs
    global groupcells
    global grouptuples

    cells = groupcells[group]
    dead = []

    reqpositions = []
    reqdig = ""
    if required is not None:
        reqpositions = [i for i in range(len(cells)) if cells[i] in required[0]]
        reqdig = required[1]

    for tup in grouptuples[group]:
        killer = None
        for i in range(len(cells)):
            if tup[i] not in validdigs[cells[i]]:
                killer = (cells[i], tup[i])
                break

        if killer is not None:
            dead.append((tup, killer))
        elif required is not None and not any(tup[i] == reqdig for i in reqpositions):
            dead.append((tup, None))

    return dead

# Narrows down the digits in the unset cells of a cage to the ones in the combinations given
# Returns the changes
def getcagechanges(group: int, alive: list):
    global grid
    global validdigs
    global groupcells

    cells = groupcells[group]
    changes = []

    for i in range(len(cells)):
        cell = cells[i]
        if grid[cell] != "0":
            continue

        possible = {tup[i] for tup in alive}
        candidates = "".join(dig for dig in validdigs[cell] if dig in possible)
        if candidates != validdigs[cell]:
            changes.append((cell, candidates))

    return changes

# The eliminations that changes to a cage rely on, which are the ones killing the dead combinations
# that have a removed digit
# extrapremises are the eliminations that a requirement given to getdead relies on
def getcagepremises(group: int, changes: list, dead: list, extrapremises = set()):
    global validdigs
    global groupcells

    cells = groupcells[group]
    premises = set()

    for (cell, candidates) in changes:
        i = cells.index(cell)
        removed = [dig for dig in validdigs[cell] if dig not in candidates]

        for (tup, killer) in dead:
            if tup[i] in removed:
                if killer is not None:
                    premises.add(killer)
                else:
                    premises |= extrapremises

    return premises

# A contradiction is a cell with no valid digits, a digit with no place left in a row or column,
# or a cage with no digit combination left
# Returns the eliminations (cell, digit) that prove it, or None if there is no contradiction
def getcontradiction():
    global grid
    global gridsize
    global validdigs
    global lines
    global groupcells

    for i in range(gridsize[2]):
        if grid[i] == "0" and validdigs[i] == "":
            return {(i, dig) for dig in getfulldigs()}

    for line in range(len(lines)):
        for dig in getlineremdigs(line):
            if findpossibledigincells(lines[line], dig) == -1:
                return {(cell, dig) for cell in lines[line]}

    for group in range(len(groupcells)):
        if not cagehasalive(group):
            return {killer for (_, killer) in getdead(group)}

    return None

# Whether a digit is already ruled out of a cell just by the digits placed in the grid,
# meaning the cell is set, or the same digit is placed in its row or column
def isruledoutbygrid(cell: int, dig: str):
    global grid
    global peers

    if grid[cell] != "0":
        return True

    return any(grid[other] == dig for other in peers[cell])

# When changes leave a cell with a single digit and place it, that also relies on
# the digits already eliminated from the cell before the changes
# Returns those eliminations (cell, digit)
def getplacementpremises(changes):
    global grid
    global validdigs

    facts = set()
    for (cell, candidates) in changes:
        if grid[cell] != "0":
            continue

        remaining = "".join(dig for dig in validdigs[cell] if dig in candidates)
        if len(remaining) == 1:
            facts |= {(cell, dig) for dig in getfulldigs() if dig not in validdigs[cell]}

    return facts

# Applies changes from a rule to a grid that may be contradictory
# Returns (True, set()) or, if a change turns out to be impossible,
# (False, the eliminations (cell, digit) that prove it)
def applysimchanges(changes):
    global grid
    global validdigs

    for (cell, candidates) in changes:
        if grid[cell] != "0":
            if len(candidates) == 1 and candidates != grid[cell]:
                return (False, set())
            continue

        remaining = "".join(dig for dig in validdigs[cell] if dig in candidates)
        if remaining == "":
            return (False, {(cell, dig) for dig in getfulldigs()})

        if len(remaining) == 1:
            grid[cell] = remaining
            updategridparams(cell)
        else:
            validdigs[cell] = remaining

    return (True, set())

# Assumes dig is in cell and applies up to maxdepth rules
# Returns (rule strings, eliminations that were already true before the assumption
# and that the contradiction relies on) or None if no contradiction is found
# Modifies the grid, so the caller has to restore it
def findcontradiction(cell: int, dig: str, subrules: str, basedigs: list, maxdepth: int):
    global grid

    def external(facts):
        return {(c, d) for (c, d) in facts if d not in basedigs[c]}

    grid[cell] = dig
    updategridparams(cell)

    steps = []
    premises = set()

    facts = getcontradiction()
    if facts is not None:
        return (steps, external(facts))

    for _ in range(maxdepth):
        (success, step, changes, stepfacts) = applyrules(subrules)
        if not success:
            return None

        steps.append(step)
        premises |= stepfacts | getplacementpremises(changes)

        (ok, facts) = applysimchanges(changes)
        if not ok:
            return (steps, external(premises | facts))

        facts = getcontradiction()
        if facts is not None:
            return (steps, external(premises | facts))

    return None

# Proof by contradiction: if assuming a cell has a digit leads to a contradiction
# using the other rules, the cell can't have that digit
# Short proofs are looked for first, and cells with the fewest valid digits are tried first
def applysearch(rules: str):
    global grid
    global validdigs

    subrules = "orcmbnp" if rules == "*" else rules.replace("s", "")

    savedgrid = grid.copy()
    saveddigs = validdigs.copy()

    cells = [i for i in range(gridsize[2]) if grid[i] == "0" and len(validdigs[i]) >= 2]
    cells.sort(key=lambda i: len(saveddigs[i]))

    for maxdepth in range(maxsearchdepth + 1):
        for cell in cells:
            for dig in saveddigs[cell]:
                found = findcontradiction(cell, dig, subrules, saveddigs, maxdepth)

                grid[:] = savedgrid
                validdigs[:] = saveddigs

                if found is None:
                    continue

                (steps, premises) = found

                stepstr = f"s({cell},{dig}"
                for step in steps:
                    stepstr += "," + step[0] + "," + step[2:-1]
                stepstr += ")"

                return (True, stepstr, [(cell, saveddigs[cell].replace(dig, ""))], premises)

    return (False, "", [], set())


def applyrules(rules: str = "*"):
    global grid
    global gridsize
    global validdigs
    global lines
    global groupcells

    # Only possible digit in a cell
    if rules == "*" or "o" in rules:
        for i in range(gridsize[2]):
            if grid[i] == "0" and len(validdigs[i]) == 1:
                premises = {(i, dig) for dig in getfulldigs() if dig != validdigs[i]}
                return (True, f"o({i},{validdigs[i]})", [(i, validdigs[i])], premises)

    # Only possible place for a digit in its row or column
    if rules == "*" or "r" in rules:
        for line in range(len(lines)):
            for dig in getlineremdigs(line):
                possible = [cell for cell in lines[line]
                            if grid[cell] == "0" and dig in validdigs[cell]]
                if len(possible) == 1:
                    cell = possible[0]
                    premises = {(other, dig) for other in lines[line] if other != cell}
                    return (True, f"r({cell},{dig})", [(cell, dig)], premises)

    # The digit combinations of a cage rule out digits in its cells
    if rules == "*" or "c" in rules:
        for group, group_cells in enumerate(groupcells):
            if all(grid[cell] != "0" for cell in group_cells):
                continue

            alive = getalive(group)
            if not alive:
                continue

            changes = getcagechanges(group, alive)
            if changes:
                premises = getcagepremises(group, changes, getdead(group))
                return (True, f"c({group_cells[0]})", changes, premises)

    # If a row or column can only have a digit in one cage, that cage has to contain it
    if rules == "*" or "m" in rules:
        for line in range(len(lines)):
            for dig in getlineremdigs(line):
                possible = [cell for cell in lines[line]
                            if grid[cell] == "0" and dig in validdigs[cell]]
                if len(possible) < 2:
                    continue

                group = cellgroups[possible[0]]
                if any(cellgroups[cell] != group for cell in possible):
                    continue

                reqpositions = [i for i in range(len(groupcells[group]))
                                if groupcells[group][i] in possible]
                alive = [tup for tup in getalive(group)
                         if any(tup[i] == dig for i in reqpositions)]
                if not alive:
                    continue

                changes = getcagechanges(group, alive)
                if changes:
                    extrapremises = {(cell, dig) for cell in lines[line] if cell not in possible}
                    premises = getcagepremises(group, changes, getdead(group, (possible, dig)), extrapremises)
                    cellstr = ",".join(str(cell) for cell in possible)
                    return (True, f"m({dig},{cellstr})", changes, premises)

    # A cage which must have a digit in cells sharing a row or column blocks it from the rest
    if rules == "*" or "b" in rules:
        for group, group_cells in enumerate(groupcells):
            unsetpos = [i for i in range(len(group_cells)) if grid[group_cells[i]] == "0"]
            if len(unsetpos) < 2:
                continue

            alive = getalive(group)
            if not alive:
                continue

            for dig in getfulldigs():
                if any(grid[cell] == dig for cell in group_cells):
                    continue
                if not all(any(tup[i] == dig for i in unsetpos) for tup in alive):
                    continue

                possible = [group_cells[i] for i in unsetpos
                            if any(tup[i] == dig for tup in alive)]
                if len(possible) < 2:
                    continue

                if len({getcellrow(cell) for cell in possible}) == 1:
                    line = getcellrow(possible[0])
                elif len({getcellcol(cell) for cell in possible}) == 1:
                    line = gridsize[0] + getcellcol(possible[0])
                else:
                    continue

                changes = []
                for cell in lines[line]:
                    if cell not in possible and grid[cell] == "0" and dig in validdigs[cell]:
                        changes.append((cell, validdigs[cell].replace(dig, "")))

                if changes:
                    cellstr = ",".join(str(cell) for cell in possible)
                    premises = set()
                    for (tup, killer) in getdead(group):
                        if not any(tup[i] == dig and group_cells[i] in possible
                                   for i in range(len(group_cells))):
                            premises.add(killer)
                    return (True, f"b({dig},{cellstr})", changes, premises)

    # Naked subsets: n cells in a row or column have only the same n possible digits
    if rules == "*" or "n" in rules:
        for line in range(len(lines)):
            line_cells = lines[line]
            unset = [cell for cell in line_cells if grid[cell] == "0"]

            for subset_size in range(2, min(len(unset), maxsubsetsize + 1)):
                for subset in combinations(getlineremdigs(line), subset_size):
                    subsetstr = "".join(subset)
                    matching = []

                    for cell in unset:
                        if len(validdigs[cell]) <= subset_size:
                            if all(dig in subsetstr for dig in validdigs[cell]):
                                matching.append(cell)

                    if len(matching) != subset_size:
                        continue

                    changes = []
                    for cell in unset:
                        if cell in matching:
                            continue
                        (has, _) = strhaschars(validdigs[cell], subsetstr)
                        if has:
                            candidates = validdigs[cell]
                            for dig in subsetstr:
                                candidates = candidates.replace(dig, "")
                            changes.append((cell, candidates))

                    if changes:
                        cellstr = ",".join(str(cell) for cell in matching)
                        premises = {(cell, dig) for cell in matching for dig in getfulldigs()
                                    if dig not in subsetstr}
                        return (True, f"n({cellstr})", changes, premises)

    # Hidden subsets: n digits occur only in n cells of a row or column
    if rules == "*" or "p" in rules:
        for line in range(len(lines)):
            line_cells = lines[line]
            unset = [cell for cell in line_cells if grid[cell] == "0"]

            for subset_size in range(2, min(len(unset), maxsubsetsize + 1)):
                for subset in combinations(getlineremdigs(line), subset_size):
                    subsetstr = "".join(subset)

                    if any(findpossibledigincells(unset, dig) == -1 for dig in subsetstr):
                        continue

                    matching = [cell for cell in unset
                                if any(dig in validdigs[cell] for dig in subsetstr)]

                    if len(matching) != subset_size:
                        continue

                    changes = []
                    for cell in matching:
                        candidates = "".join(dig for dig in validdigs[cell] if dig in subsetstr)
                        if candidates != validdigs[cell]:
                            changes.append((cell, candidates))

                    if changes:
                        cellstr = ",".join(str(cell) for cell in matching)
                        premises = {(cell, dig) for cell in line_cells if cell not in matching
                                    for dig in subsetstr}
                        return (True, f"p({cellstr})", changes, premises)

    # Assume a digit and look for a contradiction, only when nothing else works
    if rules == "*" or "s" in rules:
        return applysearch(rules)

    return (False, "", [], set())

def emit(text: str, outputfile: str):
    if outputfile == "":
        print(text)
    else:
        with open(outputfile, "a") as file:
            file.write(text + "\n")

def solvegrid(output: bool = False, outputargs = ["", False, False, False, False, "*", ""]):
    global grid
    global gridsize
    global validdigs
    global gridline

    buildalltuples()
    cagecache.clear()

    # Regions of one cell give the starting digits
    grid[:] = ["0"] * gridsize[2]
    for group, group_cells in enumerate(groupcells):
        if len(group_cells) == 1 and len(grouptuples[group]) == 1:
            grid[group_cells[0]] = grouptuples[group][0][0]

    start = grid.copy()
    steps = []
    resetgridparams()

    def fail():
        if outputargs[3]:
            if outputargs[4]:
                print("Failed to solve K-doku:\n" + getgridstr(start, True))
            else:
                print("Failed to solve K-doku:", gridline)
        return 1

    if any(len(tuples) == 0 for tuples in grouptuples):
        return fail()

    # Steps that only narrowed down valid digits are kept here until a step that
    # places a digit needs them, so unnecessary steps never end up in the output
    # Each step is stored as (step string, eliminations (cell, digit) it relies on)
    allsteps = []
    pending = []
    # Ids of the steps that are kept, the final steps are these in the order they were found
    kept = []
    # The step that eliminated each (cell, digit), not set for the starting digits
    eliminatedby = {}

    while not gridsolved():
        (success, dostep, changes, premises) = applyrules(outputargs[5])

        if not success:
            return fail()

        beforedigs = validdigs.copy()
        premises = premises | getplacementpremises(changes)

        # Digits already ruled out by placed digits don't depend on any earlier step
        premises = {(cell, dig) for (cell, dig) in premises if not isruledoutbygrid(cell, dig)}

        # Earlier changes in the same step may have placed a digit and updated this cell,
        # so a change only narrows down what the cell has now
        placed = False
        for (cell, candidates) in changes:
            if grid[cell] != "0":
                continue

            remaining = "".join(dig for dig in validdigs[cell] if dig in candidates)
            if len(remaining) == 1:
                grid[cell] = remaining
                updategridparams(cell)
                placed = True
            else:
                validdigs[cell] = remaining

        stepid = len(allsteps)
        allsteps.append((dostep, premises))

        for cell in range(gridsize[2]):
            for dig in beforedigs[cell]:
                if dig not in validdigs[cell]:
                    eliminatedby[(cell, dig)] = stepid

        if not placed:
            pending.append(stepid)
            continue

        # This step placed a digit, so find the pending steps it depends on
        needed = set()
        todo = [eliminatedby.get(fact) for fact in premises]
        while todo:
            dep = todo.pop()
            if dep is None or dep not in pending or dep in needed:
                continue

            needed.add(dep)
            todo.extend(eliminatedby.get(fact) for fact in allsteps[dep][1])

        for dep in needed:
            pending.remove(dep)

        kept.extend(needed)
        kept.append(stepid)

    # Keeping the original order means every step still works when it is replayed
    # after only the kept steps
    steps = [allsteps[stepid][0] for stepid in sorted(kept)]

    if not verifysolution(grid):
        print("ERROR")
        exit(1)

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