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
maxsearchdepth = 6


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A grid is given by one number (board side length), followed by the region")
    print("number (1, 2, ...) of each cell, followed by one clue for each region")
    print("A clue is a target number followed by an operation: + - x / =")
    print("(* also works for x, and a plain number is the same as the number followed by =)")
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

# The eliminations that each removed digit of a cage's changes relies on, which are the ones
# killing the dead combinations that have that digit in that cell
# extrapremises are the eliminations that a requirement given to getdead relies on
# Returns {(cell, digit): eliminations it relies on}
def getcagepremises(group: int, changes: list, dead: list, extrapremises = set()):
    global validdigs
    global groupcells

    cells = groupcells[group]
    premises = {}

    for (cell, candidates) in changes:
        i = cells.index(cell)

        for dig in validdigs[cell]:
            if dig in candidates:
                continue

            facts = set()
            for (tup, killer) in dead:
                if tup[i] == dig:
                    if killer is not None:
                        facts.add(killer)
                    else:
                        facts |= extrapremises

            premises[(cell, dig)] = facts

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

# The digits a step eliminates and what each elimination relies on
# premises is either one set of eliminations for the whole step, or a dictionary
# with the eliminations each eliminated (cell, digit) relies on
# Has to be called before the changes are applied
# Returns {(cell, digit): eliminations it relies on}
def getelimpremises(changes, premises):
    global grid
    global validdigs

    res = {}
    for (cell, candidates) in changes:
        if grid[cell] != "0":
            continue

        for dig in validdigs[cell]:
            if dig not in candidates:
                res[(cell, dig)] = premises[(cell, dig)] if isinstance(premises, dict) else premises

    return res

# When changes leave a cell with a single digit and place it, that relies on what ruled out
# the other digits of the cell: the eliminations the step makes in it, and the digits that were
# already eliminated. Not for r, which doesn't care about the digits of the cell, as
# the digit has no other place in its row or column
# Has to be called before the changes are applied
# Returns the eliminations (cell, digit) the placements rely on
def getplacementdemands(step: str, changes, elimpremises):
    global grid
    global validdigs

    facts = set()
    for (cell, candidates) in changes:
        if grid[cell] != "0":
            continue

        remaining = "".join(dig for dig in validdigs[cell] if dig in candidates)
        if len(remaining) != 1:
            continue

        for dig in validdigs[cell]:
            if dig != remaining:
                facts |= elimpremises.get((cell, dig), set())

        if step[0] != "r":
            facts |= {(cell, dig) for dig in getfulldigs() if dig not in validdigs[cell]}

    return facts

# Finds everything the given eliminations rely on
# provider is the step that eliminated each (cell, digit), and stepprem is for each step
# what each of its eliminations relies on
# Returns (the steps needed, eliminations nothing provided)
def getdependencies(facts, provider: dict, stepprem: dict):
    needed = set()
    external = set()
    seen = set()
    todo = list(facts)

    while todo:
        fact = todo.pop()
        if fact in seen:
            continue
        seen.add(fact)

        step = provider.get(fact)
        if step is None:
            external.add(fact)
            continue

        needed.add(step)
        todo.extend(stepprem[step].get(fact, ()))

    return (needed, external)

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
# Only the rules that the contradiction actually relies on are kept
# Returns (rule strings, eliminations that were already true before the assumption
# and that the contradiction relies on) or None if no contradiction is found
# Modifies the grid, so the caller has to restore it
def findcontradiction(cell: int, dig: str, subrules: str, basedigs: list, maxdepth: int):
    global grid
    global gridsize
    global validdigs

    grid[cell] = dig
    updategridparams(cell)

    # The step that eliminated each (cell, digit), the assumption is step -1
    # Eliminations that were already true before it have no step
    provider = {}
    stepprem = {-1 : {}}
    stepstrs = []

    for i in range(gridsize[2]):
        for d in basedigs[i]:
            if d not in validdigs[i]:
                provider[(i, d)] = -1

    def result(facts):
        (needed, external) = getdependencies(facts, provider, stepprem)
        needed.discard(-1)
        return ([stepstrs[step] for step in sorted(needed)], external)

    facts = getcontradiction()
    if facts is not None:
        return result(facts)

    for stepid in range(maxdepth):
        (success, step, changes, premises) = applyrules(subrules)
        if not success:
            return None

        elimpremises = getelimpremises(changes, premises)
        demands = getplacementdemands(step, changes, elimpremises)
        beforedigs = validdigs.copy()

        (ok, simfacts) = applysimchanges(changes)

        stepstrs.append(step)
        stepprem[stepid] = {}
        for i in range(gridsize[2]):
            for d in beforedigs[i]:
                if d not in validdigs[i]:
                    provider[(i, d)] = stepid
                    # Digits ruled out by a placed digit rely on what placed it
                    stepprem[stepid][(i, d)] = elimpremises.get((i, d), demands)

        if not ok:
            # The change that created the contradiction isn't applied, so it relies on
            # what the step relies on
            facts = {fact for fact in simfacts if fact[1] not in validdigs[fact[0]]}
            for factset in elimpremises.values():
                facts |= factset
            return result(facts | demands)

        facts = getcontradiction()
        if facts is not None:
            return result(facts)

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

# Finds the row or column that contains all of the cells, or -1
def getsharedline(cells: list):
    global lines

    for line in range(len(lines)):
        if all(cell in lines[line] for cell in cells):
            return line

    return -1

# Narrows down the digits of cells like a rule would, placing a cell with a single digit left
# Returns False if a cell is left with no digits
def applyreplaychanges(changes):
    global grid
    global validdigs

    for (cell, candidates) in changes:
        if grid[cell] != "0":
            continue

        remaining = "".join(dig for dig in validdigs[cell] if dig in candidates)
        if remaining == "":
            return False

        if len(remaining) == 1:
            grid[cell] = remaining
            updategridparams(cell)
        else:
            validdigs[cell] = remaining

    return True

# Does what a step from the output says to the current grid, finding the deductions
# for itself. This is what a person following the steps does
# Returns False if the step doesn't work in this situation, "contradiction" if
# it leads to a contradiction, and True otherwise
def applystep(step: str):
    global grid
    global validdigs
    global groupcells
    global cellgroups
    global lines

    rule = step[0]
    args = step[2:-1].split(",")

    if rule == "o":
        cell = int(args[0])
        if grid[cell] != "0" or validdigs[cell] != args[1]:
            return False

        grid[cell] = args[1]
        updategridparams(cell)
        return True

    if rule == "r":
        cell = int(args[0])
        for line in (getcellrow(cell), gridsize[0] + getcellcol(cell)):
            if args[1] not in getlineremdigs(line):
                continue

            possible = [other for other in lines[line]
                        if grid[other] == "0" and args[1] in validdigs[other]]
            if possible == [cell]:
                grid[cell] = args[1]
                updategridparams(cell)
                return True

        return False

    if rule == "c":
        group = cellgroups[int(args[0])]
        alive = getalive(group)
        if not alive:
            return "contradiction"

        return True if applyreplaychanges(getcagechanges(group, alive)) else "contradiction"

    if rule == "m":
        dig = args[0]
        cells = [int(arg) for arg in args[1:]]
        line = getsharedline(cells)
        if line == -1:
            return False

        possible = [cell for cell in lines[line] if grid[cell] == "0" and dig in validdigs[cell]]
        if not possible or not set(possible) <= set(cells):
            return False

        group = cellgroups[cells[0]]
        positions = [i for i in range(len(groupcells[group])) if groupcells[group][i] in possible]
        alive = [tup for tup in getalive(group) if any(tup[i] == dig for i in positions)]
        if not alive:
            return "contradiction"

        return True if applyreplaychanges(getcagechanges(group, alive)) else "contradiction"

    if rule == "b":
        dig = args[0]
        cells = [int(arg) for arg in args[1:]]
        line = getsharedline(cells)
        if line == -1:
            return False

        group = cellgroups[cells[0]]
        alive = getalive(group)
        positions = [i for i in range(len(groupcells[group]))
                     if groupcells[group][i] in cells and grid[groupcells[group][i]] == "0"]
        if not alive or not all(any(tup[i] == dig for i in positions) for tup in alive):
            return False

        changes = [(cell, validdigs[cell].replace(dig, "")) for cell in lines[line]
                   if cell not in cells and grid[cell] == "0"]
        return True if applyreplaychanges(changes) else "contradiction"

    if rule == "n":
        cells = [int(arg) for arg in args]
        line = getsharedline(cells)
        if line == -1:
            return False

        digs = set("".join(validdigs[cell] for cell in cells))
        if len(digs) > len(cells):
            return False

        changes = [(cell, "".join(dig for dig in validdigs[cell] if dig not in digs))
                   for cell in lines[line] if cell not in cells and grid[cell] == "0"]
        return True if applyreplaychanges(changes) else "contradiction"

    if rule == "p":
        cells = [int(arg) for arg in args]
        line = getsharedline(cells)
        if line == -1:
            return False

        digs = set()
        for dig in getlineremdigs(line):
            possible = [cell for cell in lines[line] if grid[cell] == "0" and dig in validdigs[cell]]
            if possible and set(possible) <= set(cells):
                digs.add(dig)
        if len(digs) != len(cells):
            return False

        changes = [(cell, "".join(dig for dig in validdigs[cell] if dig in digs)) for cell in cells]
        return True if applyreplaychanges(changes) else "contradiction"

    if rule == "s":
        cell = int(args[0])
        if grid[cell] != "0" or args[1] not in validdigs[cell]:
            return False

        savedgrid = grid.copy()
        saveddigs = validdigs.copy()

        grid[cell] = args[1]
        updategridparams(cell)

        found = getcontradiction() is not None
        i = 2
        while not found and i < len(args):
            j = i + 1
            while j < len(args) and not args[j].isalpha():
                j += 1

            result = applystep(f"{args[i]}({','.join(args[i + 1:j])})")
            if result is False:
                break
            found = result == "contradiction" or getcontradiction() is not None
            i = j

        grid[:] = savedgrid
        validdigs[:] = saveddigs

        if not found:
            return False

        return True if applyreplaychanges([(cell, validdigs[cell].replace(args[1], ""))]) else "contradiction"

    return False

# Unnecessary steps can be left over, for example when a later step repeats the work of an earlier
# one. Every step that doesn't place a digit is tried without, starting from the last one,
# and is left out if the steps that are left still solve the grid when done from the start
def trimsteps(steps: list, start: list):
    global grid

    solved = grid.copy()

    def replay(trial):
        grid[:] = start
        resetgridparams()

        for step in trial:
            if applystep(step) is not True:
                return False

        return gridsolved()

    keep = [True] * len(steps)

    # If the steps can't be replayed, they are better left alone
    if replay(steps):
        for i in range(len(steps) - 1, -1, -1):
            if steps[i][0] in "or":
                continue

            keep[i] = False
            if not replay([steps[j] for j in range(len(steps)) if keep[j]]):
                keep[i] = True

    grid[:] = solved

    return [steps[i] for i in range(len(steps)) if keep[i]]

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

    # Each step is stored as its step string, what each of its eliminations (cell, digit)
    # relies on, and, if it placed a digit, what the placement relies on
    allsteps = []
    stepprem = []
    placements = []
    # The step that eliminated each (cell, digit), not set for the starting digits
    eliminatedby = {}

    while not gridsolved():
        (success, dostep, changes, premises) = applyrules(outputargs[5])

        if not success:
            return fail()

        elimpremises = getelimpremises(changes, premises)
        demands = getplacementdemands(dostep, changes, elimpremises)

        # Digits already ruled out by placed digits don't depend on any earlier step
        elimpremises = {fact: {f for f in facts if not isruledoutbygrid(f[0], f[1])}
                        for (fact, facts) in elimpremises.items()}
        demands = {f for f in demands if not isruledoutbygrid(f[0], f[1])}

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
        allsteps.append(dostep)
        stepprem.append(elimpremises)
        placements.append(demands if placed else None)

        for fact in elimpremises:
            eliminatedby[fact] = stepid

    # Steps that place a digit are always kept, and so is every step that eliminated
    # something they rely on, or something those steps rely on
    placingsteps = [stepid for stepid in range(len(allsteps)) if placements[stepid] is not None]
    demands = set()
    for stepid in placingsteps:
        demands |= placements[stepid]

    (needed, _) = getdependencies(demands, eliminatedby, stepprem)

    # Keeping the original order means every step still works when it is replayed
    # after only the kept steps
    steps = [allsteps[stepid] for stepid in sorted(needed | set(placingsteps))]
    steps = trimsteps(steps, start)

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