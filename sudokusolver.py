import sys
import os
from itertools import combinations


grid = []
validdigs = []
remcoldigs = []
remrowdigs = []
remunitdigs = []

allrules = "ourcnplxyzs"


def printhelp():
    print("Usage: ", sys.argv[0], " <file|grid>")
    print("A  grid is 81 digits, 0 is used for empty cells")
    print("A file consists of lines of grids")
    print("")
    print("-h --help             Print this message")
    print("--output <file>       Outputs to file")
    print("--steps               Output steps along with solution")
    print("--start               Output starting grid along with solution")
    print("--format              Print sudoku boards in a human-readable format")
    print("--allow <rulestr>     Only allow these rules to be used")
    print("--disallow <rulestr>  Don't allow these rules to be used")
    print("--rules               Print the rules used in --steps")
    print("--filter <filter>     Filter out certain sudokus")
    print("")
    print("A filter is a comma-separated list of expressions")
    print("For example 'steps<=50' filters out solutions which")
    print("take more than 50 steps")
    print("Filters support the following variables:")
    print("startdigs            The amount of starting digits")
    print("steps                The total amount of steps")
    print("rules                The amount of unique rules used")
    print("numx                 The amount of times rule 'x' was used")

    return 0

def printrules():
    print("Rules are of form rule(args)")
    print("")
    print("o(x,y)       Only possible digit at x is y")
    print("u(x,y)       Only possible place for y in x's unit")
    print("r(x,y)       Only possible place for y in x's row")
    print("c(x,y)       Only possible place for y in x's column")
    # For example cells [2, 3], [2, 3] means no other 2 or 3 in group,
    # This also extends to just where n cells have non-zero subset of the same n digits, 
    # for example [2, 3], [3, 4], [2, 4] means no other 2, 3, or 4 in group
    # t is r if group is a row, c if column, and u if unit
    print("n(t,x1,...,xn) These cells all have only the same n possible digits")
    # For example cells [2, 3], [2, 3, 4] with no 2 or 3 elsewhere means 4 can be removed
    print("p(x1,...,xn) These cells must all have the same set of digits")
    # For example a block with [2, 3], [1, 2, 4] on same row, means no other 2 in the row,
    # assuming the block has no other cell with 2
    print("l(d,x1,x2)   These cells in same block have a digit d which blocks a row or column")
    # Four cells parallel both ways have a same possible digit that doesn't appear elsewhere
    # on the rows or columns, so other digits from the columns / rows can then be removed
    print("x(d,t,x1,...,x4) \"X-wing\" technique")
    # One cell with only [x, y], and two cells in the same block, row, or column with only [x, z] and [y, z]
    # (z should be the same), then at all "intersections" (can be multiple in same block as one of the two) of those two cells, z can be removed
    print("y(d,x1,x2,x3)  \"Y-wing\" technique")
    # Like a 3x3 X-wing, nine cells parallel both ways have a same possible digits that doesn't appear
    # elsewhere on the rows or columns, so other digits from the columns / rows can then be removed
    print("z(d,t,x1,...,x9) \"Swordfish\" technique")
    # Two cells with y are on same row / column (which may have other y), two cells are on the same column / row
    # as cell 1 and 2 respectively, and are not on the same row / column as each other
    # There are also no other y in the column / row of cell 3 and 4 (other than cell 1 or 2)
    # Then any cells that intersect both 3 and 4 cannot have y
    #print("k(x1,...,x4) \"Skyscraper\" technique")
    # Like a skyscraper but cell 1 and 2 are in the same block, and 3 and 4 are oriented orthogonally from that block
    # Their intersection (one cell) then cannot have y
    #print("2(x1,...,x4) \"2-String kite technique")

    # Maybe combine skyscraper, 2-string kite, and crane as an AIC rule?
    # Two strong links (one is false means other is true) connected by a weak link (one is true means other is false)
    # means that any cell that see both strong link endpoints cannot have y

    #print("b(x1,y,...,xn) x1 sees both parities of strongly-linked chain of xi, cannot have y")

    print("s(x,y)       Basic recursive search, used when all other rules fail")

def setgrid(gridstr: str):
    global grid

    grid = [gridstr[i] for i in range(len(gridstr))]

def validategrid(printerr: bool = True):
    global grid

    if len(grid) != 81:
        if printerr:
            print("Invalid grid: ", grid, "\nGrids must be 81 characters long")
        return False
    for i in range(len(grid)):
        if not grid[i].isdigit():
            if printerr:
                print("Invalid grid: ", grid, "\nGrids must contain only digits")
            return False

    return True

def verifysolution(grid):
    for group in getallgroups():
        grouphas = [0,0,0,0,0,0,0,0,0]

        for cell in group:
            if grid[cell] == "0":
                return False

            grouphas[int(grid[cell]) - 1] += 1

        for i in range(9):
            if grouphas[i] != 1:
                return False

    return True

def filtergrid(filter: str, steps: list, start: list):
    translation = str.maketrans("", "", " \t\n\r")
    filter = filter.translate(translation)

    if filter == "":
        return True

    variables = {"startdigs" : 0, "steps" : len(steps), "rules" : 0}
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
        if comparator == ">=":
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

def getgridstr(grid, formatted = False):
    s = ""
    if not formatted:
        for i in range(len(grid)):
            s = s + grid[i]
    
    else:
        for i in range(len(grid)):
            if i%3 == 0 and i%9 != 0:
                s = s + "|"
            if i%27 == 0 and i != 0:
                s = s + "---------+---------+---------\n"
            s = s + f" {grid[i]} "
            if i%9 == 8:
                s = s + "\n"
    
    return s

def gridsolved():
    return not ("0" in grid)

def getcellrow(cell: int):
    return cell//9

def getcellcol(cell: int):
    return cell%9

def getcellunit(cell: int):
    return ((cell%9)//3) + 3*((cell//9)//3)

def getcellgroups(cell: int):
    return [getrowcells(getcellrow(cell)), getcolcells(getcellcol(cell)), getunitcells(getcellunit(cell))]

def getallgroups():
    res = []
    for r in range(9):
        res.append(getrowcells(r))
    for c in range(9):
        res.append(getcolcells(c))
    for u in range(9):
        res.append(getunitcells(u))

    return res

def getgrouptype(group: list):   # Returns "r", "c", or "u"
    col = -1
    row = -1
    for cell in group:
        cellcol = getcellcol(cell)
        cellrow = getcellrow(cell)

        if col == -1 or col == cellcol:
            col = cellcol
        else:
            col = -2

        if row == -1 or row == cellrow:
            row = cellrow
        else:
            row = -2

    if col == -2 and row == -2:
        return "u"
    elif col == -2:
        return "r"
    else:
        return "c"


def getrowcells(row: int):
    return [row*9 + c for c in range(9)]

def getcolcells(col: int):
    return [9*r + col for r in range(9)]

def getunitcells(unit: int):
    r = 3*(unit//3)
    c = 3*(unit%3)
    return [9*(r) + (c) + 9*(i//3) + (i%3) for i in range(9)]

def countcellspossibledigcounts(cells):
    global validdigs

    res = {"1" : 0, "2" : 0, "3" : 0, "4" : 0, "5" : 0,"6" : 0, "7" : 0,"8" : 0, "9" : 0}

    for i in cells:
        for c in validdigs[i]:
            res[c] += 1

    return res

def findpossibledigincells(cells, dig: str):
    global validdigs

    for i in cells:
        if dig in validdigs[i]:
            return i

    return -1

def gridcellisset(cell: int):
    return grid[cell] != "0"

# Generate all n-element subsets of 1-9 (ordered)
def generatesubsets(n: int):
    cur = [i for i in range(1, n + 1)]
    yield cur

    while True:

        incindex = n - 1
        while cur[incindex] == 9 + incindex - (n - 1):
            incindex -= 1
            if incindex == -1:
                return

        newdig = cur[incindex] + 1
        for ind in range(incindex, n):
            if newdig > 9:
                return

            cur[ind] = newdig
            newdig += 1

        yield cur

def generatestrsubsets(n: int):
    cur = ""
    for i in range(1, n + 1):
        cur = cur + str(i)
    yield cur

    while True:

        incindex = n - 1
        while int(cur[incindex]) == 9 + incindex - (n - 1):
            incindex -= 1
            if incindex == -1:
                return

        newdig = int(cur[incindex]) + 1
        for ind in range(incindex, n):
            if newdig > 9:
                return

            cur = cur[:ind] + str(newdig) + cur[ind+1:]
            newdig += 1

        yield cur

def isstrsubset(subsetstr: str, wholestr: str):
    subsetlen = len(subsetstr)
    if subsetlen == 0:
        return True
    subseti = 0

    for i in range(0, len(wholestr)):
        if wholestr[i] == subsetstr[subseti]:
            subseti += 1

            if subseti == subsetlen:
                return True

    return False

def strhaschars(checkstr: str, chars: str):
    res = ""
    charslen = len(chars)

    for i in range(charslen):
        if chars[i] in checkstr:
            res = res + chars[i]

    return (len(res) != 0, res)

def strlackschars(checkstr: str, chars: str):
    res = ""
    charslen = len(chars)

    for i in range(charslen):
        if chars[i] not in checkstr:
            res = res + chars[i]

    return (len(res) != 0, res)

# Resets validdigs, remcoldigs, remrowdigs, and remunitdigs
def resetgridparams():
    global grid
    global validdigs
    global remcoldigs
    global remrowdigs
    global remunitdigs
    
    validdigs = ["123456789" for i in range(81)]
    remcoldigs = ["123456789" for i in range(9)]
    remrowdigs = ["123456789" for i in range(9)]
    remunitdigs = ["123456789" for i in range(9)]

    for i in range(81):
        c = grid[i]
        if c != "0":
            validdigs[i] = c

            col = getcellcol(i)
            row = getcellrow(i)
            unit = getcellunit(i)

            remcoldigs[col] = remcoldigs[col].replace(c, "")
            for celli in getcolcells(col):
                if i == celli:
                    continue
                validdigs[celli] = validdigs[celli].replace(c, "")

            remrowdigs[row] = remrowdigs[row].replace(c, "")
            for celli in getrowcells(row):
                if i == celli:
                    continue
                validdigs[celli] = validdigs[celli].replace(c, "")

            remunitdigs[unit] = remunitdigs[unit].replace(c, "")
            for celli in getunitcells(unit):
                if i == celli:
                    continue
                validdigs[celli] = validdigs[celli].replace(c, "")

def updategridparams(i: int):
    global grid
    global validdigs
    global remcoldigs
    global remrowdigs
    global remunitdigs

    c = grid[i]
    if c != "0":
        validdigs[i] = c

        col = getcellcol(i)
        row = getcellrow(i)
        unit = getcellunit(i)

        remcoldigs[col] = remcoldigs[col].replace(c, "")
        for celli in getcolcells(col):
            if i == celli:
                continue
            validdigs[celli] = validdigs[celli].replace(c, "")

        remrowdigs[row] = remrowdigs[row].replace(c, "")
        for celli in getrowcells(row):
            if i == celli:
                continue
            validdigs[celli] = validdigs[celli].replace(c, "")

        remunitdigs[unit] = remunitdigs[unit].replace(c, "")
        for celli in getunitcells(unit):
            if i == celli:
                continue
            validdigs[celli] = validdigs[celli].replace(c, "")


def applyrules(rules: str = "*"):
    global grid
    global validdigs
    global remcoldigs
    global remrowdigs
    global remunitdigs

    # BASIC RULE
    if rules == "*" or "o" in rules:
        for i in range(81):
            if grid[i] == "0" and len(validdigs[i]) == 1:

                return (True, f"o({i},{validdigs[i]})", [(i, validdigs[i])])

    if rules == "*" or "r" in rules:
        # CHECK IF ROW HAS ONLY ONE POSSIBLE PLACE FOR y
        for r in range(9):
            possiblecounts = countcellspossibledigcounts(getrowcells(r))

            for rowdig in remrowdigs[r]:
                if possiblecounts[rowdig] == 1:
                    celli = findpossibledigincells(getrowcells(r), rowdig)

                    return (True, f"r({celli},{rowdig})", [(celli, rowdig)])

    if rules == "*" or "c" in rules:
        # CHECK IF COL HAS ONLY ONE POSSIBLE PLACE FOR y
        for c in range(9):
            possiblecounts = countcellspossibledigcounts(getcolcells(c))

            for coldig in remcoldigs[c]:
                if possiblecounts[coldig] == 1:
                    celli = findpossibledigincells(getcolcells(c), coldig)

                    return (True, f"c({celli},{coldig})", [(celli, coldig)])
            
    if rules == "*" or "u" in rules:
        # CHECK IF UNIT HAS ONLY ONE POSSIBLE PLACE FOR y
        for u in range(9):
            possiblecounts = countcellspossibledigcounts(getunitcells(u))

            for unitdig in remunitdigs[u]:
                if possiblecounts[unitdig] == 1:
                    celli = findpossibledigincells(getunitcells(u), unitdig)

                    return (True, f"u({celli},{unitdig})", [(celli, unitdig)])

    #Matches if a set of n cells in a group each have a subset of the same n digits
    #For example [1, 2, 4], [1, 4], and [2, 4] in a unit means no other 1, 2, or 4 in that unit
    if rules == "*" or "n" in rules:
        for group in getallgroups():

            for subsetsize in range(2, 9):

                for subset in generatestrsubsets(subsetsize):

                    matchingcellcount = 0
                    matchingcells = []

                    for cell in group:
                        if grid[cell] == "0" and isstrsubset(validdigs[cell], subset):
                            matchingcellcount += 1
                            matchingcells.append(cell)

                    if matchingcellcount != subsetsize:
                        continue

                    changes = []

                    translation = str.maketrans("", "", subset)
                    matchingi = 0
                    for cell in group:
                        if matchingi < subsetsize and cell == matchingcells[matchingi]:
                            matchingi += 1
                            continue

                        (has, chars) = strhaschars(validdigs[cell], subset)
                        if has:
                            changes.append((cell, validdigs[cell].translate(translation)))
                        
                    if len(changes) != 0:
                        matchingcellstr = ""
                        for cell in matchingcells:
                            matchingcellstr = matchingcellstr + "," + str(cell)
                        return (True, f"n({getgrouptype(group)}{matchingcellstr})", changes)

    #Matches if a set of n cells in a group together have n digits that aren't present elsewhere
    #For example [1, 2, 4], [1, 4] in a unit with no 1 or 4 elsewhere, means 2 can be removed
    if rules == "*" or "p" in rules:
        for group in getallgroups():
            digcells = {"1":[],"2":[],"3":[],"4":[],"5":[],"6":[],"7":[],"8":[],"9":[]}
            for cell in group:
                if grid[cell] != "0":
                    continue

                for c in validdigs[cell]:
                    digcells[c].append(cell)
            

            for subsetsize in range(2, 9):

                for subset in generatestrsubsets(subsetsize):

                    matchingcellcount = 0
                    matchingcells = []
                    invaliddig = False

                    for dig in subset:
                        if len(digcells[dig]) <= 1:
                            invaliddig = True
                            break
                        
                        for cell in digcells[dig]:
                            if cell not in matchingcells:
                                matchingcells.append(cell)
                                matchingcellcount += 1

                    if matchingcellcount != subsetsize or invaliddig:
                        continue

                    changes = []

                    nonmatchdigs = "123456789".translate(str.maketrans("", "", subset))
                    translation = str.maketrans("", "", nonmatchdigs)
                    
                    for cell in matchingcells:

                        (has, chars) = strhaschars(validdigs[cell], nonmatchdigs)
                        if has:
                            changes.append((cell, validdigs[cell].translate(translation)))
                        
                    if len(changes) != 0:
                        matchingcellstr = ""
                        for cell in matchingcells:
                            matchingcellstr = matchingcellstr + "," + str(cell)
                        return (True, f"p({matchingcellstr[1:]})", changes)

     # For example a block with [2, 3], [1, 2, 4] on same row, means no other 2 in the row,
    # assuming the block has no other cell with 2
    if rules == "*" or "l" in rules:
        units = [getunitcells(i) for i in range(9)]

        for unitcells in units:

            digcells = {"1":[],"2":[],"3":[],"4":[],"5":[],"6":[],"7":[],"8":[],"9":[]}
            for cell in unitcells:
                if grid[cell] != "0":
                    continue

                for c in validdigs[cell]:
                    digcells[c].append(cell)

            #For every digit, check if all those cells are in a line
            for digint in range(1, 9+1):
                cells = digcells[str(digint)]

                cellen = len(cells)
                if cellen > 3 or cellen <= 1:
                    continue

                row = getcellrow(cells[0])
                col = getcellcol(cells[0])
                for i in range(1, cellen):
                    if row != getcellrow(cells[i]):
                        row = -1
                    if col != getcellcol(cells[i]):
                        col = -1

                if row == -1 and col == -1:
                    continue

                changes = []

                unit = getcellunit(cells[0])
                
                if row == -1:
                    # Block the column
                    for i in range(9):
                        cell = i * 9 + col
                        if getcellunit(cell) == unit:
                            continue

                        (has, chars) = strhaschars(validdigs[cell], str(digint))
                        if has:
                            changes.append((cell, validdigs[cell].translate(str.maketrans("", "", str(digint)))))

                else:
                    # Block the row
                    for i in range(9):
                        cell = row * 9 + i
                        if getcellunit(cell) == unit:
                            continue

                        (has, chars) = strhaschars(validdigs[cell], str(digint))
                        if has:
                            changes.append((cell, validdigs[cell].translate(str.maketrans("", "", str(digint)))))
                
                if len(changes) != 0:
                    return (True, f"l({digint},{cells[0]},{cells[1]})", changes)

    # X-wing: two rows (or columns) each contain a digit in exactly two
    # matching positions.  The digit can then be removed from the other
    # cells in the two columns (or rows).
    if rules == "*" or "x" in rules:
        for dig in "123456789":
            # Row-based X-wing
            row_candidates = []
            for r in range(9):
                cells = [cell for cell in getrowcells(r)
                         if grid[cell] == "0" and dig in validdigs[cell]]
                if len(cells) == 2:
                    row_candidates.append((r, cells))

            for first, second in combinations(row_candidates, 2):
                firstcols = {getcellcol(cell) for cell in first[1]}
                secondcols = {getcellcol(cell) for cell in second[1]}
                if firstcols != secondcols:
                    continue

                changes = []
                for col in firstcols:
                    for cell in getcolcells(col):
                        if getcellrow(cell) in (first[0], second[0]):
                            continue
                        if dig in validdigs[cell] and grid[cell] == "0":
                            changes.append((cell, validdigs[cell].replace(dig, "")))

                if changes:
                    pattern = first[1] + second[1]
                    patternstr = ",".join(str(cell) for cell in pattern)
                    return (True, f"x({dig},r,{patternstr})", changes)

            # Column-based X-wing
            col_candidates = []
            for c in range(9):
                cells = [cell for cell in getcolcells(c)
                         if grid[cell] == "0" and dig in validdigs[cell]]
                if len(cells) == 2:
                    col_candidates.append((c, cells))

            for first, second in combinations(col_candidates, 2):
                firstrows = {getcellrow(cell) for cell in first[1]}
                secondrows = {getcellrow(cell) for cell in second[1]}
                if firstrows != secondrows:
                    continue

                changes = []
                for row in firstrows:
                    for cell in getrowcells(row):
                        if getcellcol(cell) in (first[0], second[0]):
                            continue
                        if dig in validdigs[cell] and grid[cell] == "0":
                            changes.append((cell, validdigs[cell].replace(dig, "")))

                if changes:
                    pattern = first[1] + second[1]
                    patternstr = ",".join(str(cell) for cell in pattern)
                    return (True, f"x({dig},c,{patternstr})", changes)

    # Y-wing: a two-candidate pivot shares a row, column, or box with
    # two two-candidate wings.  The wings contain the pivot's digits plus
    # a common z digit, which can be removed from their common peers.
    if rules == "*" or "y" in rules:
        emptycells = [cell for cell in range(81) if grid[cell] == "0"]

        for pivot in emptycells:
            pivotdigs = validdigs[pivot]
            if len(pivotdigs) != 2:
                continue

            pivotgroups = set(getcellgroups(pivot)[0] + getcellgroups(pivot)[1] + getcellgroups(pivot)[2])

            for wing1 in emptycells:
                if wing1 == pivot or wing1 not in pivotgroups:
                    continue
                wing1digs = validdigs[wing1]
                if len(wing1digs) != 2:
                    continue

                for wing2 in emptycells:
                    if wing2 == pivot or wing2 == wing1 or wing2 not in pivotgroups:
                        continue
                    wing2digs = validdigs[wing2]
                    if len(wing2digs) != 2:
                        continue

                    # Find z and separate the pivot digits: pivot = {x,y},
                    # wing1 = {x,z}, wing2 = {y,z}.
                    common = set(wing1digs) & set(wing2digs)
                    for z in common:
                        x_options = set(pivotdigs) & set(wing1digs)
                        y_options = set(pivotdigs) & set(wing2digs)
                        for x in x_options:
                            y = next((dig for dig in y_options if dig != x), None)
                            if y is None:
                                continue
                            if pivotdigs != "".join(sorted((x, y))):
                                continue
                            if set(wing1digs) != set((x, z)):
                                continue
                            if set(wing2digs) != set((y, z)):
                                continue

                            # The two wings must see each other.
                            wing1groups = set(getcellgroups(wing1)[0] + getcellgroups(wing1)[1] + getcellgroups(wing1)[2])
                            wing2groups = set(getcellgroups(wing2)[0] + getcellgroups(wing2)[1] + getcellgroups(wing2)[2])
                            if wing1 not in wing2groups or wing2 not in wing1groups:
                                continue

                            changes = []
                            for cell in wing1groups & wing2groups:
                                if cell in (wing1, wing2) or grid[cell] != "0":
                                    continue
                                if z in validdigs[cell]:
                                    changes.append((cell, validdigs[cell].replace(z, "")))

                            if changes:
                                return (True, f"y({z},{pivot},{wing1},{wing2})", changes)

    # Swordfish: three rows (or columns) contain a digit in a union of
    # exactly three columns (or rows).  Remove the digit from the other
    # cells in those three columns (or rows).
    if rules == "*" or "z" in rules:
        for dig in "123456789":
            row_candidates = []
            for r in range(9):
                cells = [cell for cell in getrowcells(r)
                         if grid[cell] == "0" and dig in validdigs[cell]]
                if 2 <= len(cells) <= 3:
                    row_candidates.append((r, cells))

            for rows in combinations(row_candidates, 3):
                cols = set()
                for _, cells in rows:
                    cols.update(getcellcol(cell) for cell in cells)
                if len(cols) != 3:
                    continue

                selectedrows = {row for row, _ in rows}
                changes = []
                for col in cols:
                    for cell in getcolcells(col):
                        if getcellrow(cell) in selectedrows:
                            continue
                        if grid[cell] == "0" and dig in validdigs[cell]:
                            changes.append((cell, validdigs[cell].replace(dig, "")))

                if changes:
                    pattern = [r * 9 + c for r in selectedrows for c in cols]
                    patternstr = ",".join(str(cell) for cell in sorted(pattern))
                    return (True, f"z({dig},r,{patternstr})", changes)

            col_candidates = []
            for c in range(9):
                cells = [cell for cell in getcolcells(c)
                         if grid[cell] == "0" and dig in validdigs[cell]]
                if 2 <= len(cells) <= 3:
                    col_candidates.append((c, cells))

            for cols in combinations(col_candidates, 3):
                selectedrows = set()
                for _, cells in cols:
                    selectedrows.update(getcellrow(cell) for cell in cells)
                if len(selectedrows) != 3:
                    continue

                selectedcols = {col for col, _ in cols}
                changes = []
                for row in selectedrows:
                    for cell in getrowcells(row):
                        if getcellcol(cell) in selectedcols:
                            continue
                        if grid[cell] == "0" and dig in validdigs[cell]:
                            changes.append((cell, validdigs[cell].replace(dig, "")))

                if changes:
                    pattern = [r * 9 + c for r in selectedrows for c in selectedcols]
                    patternstr = ",".join(str(cell) for cell in sorted(pattern))
                    return (True, f"z({dig},c,{patternstr})", changes)



    #Returns (success, step, celli, val)
    return (False, "", [])

def solvegrid(output: bool = False, outputargs = ["", False, False, False, False, "*", ""]):
    global grid
    global validdigs
    global remcoldigs
    global remrowdigs
    global remunitdigs

    start = grid.copy()
    steps = []

    resetgridparams()

    while not gridsolved():
        (success, dostep, changes) = applyrules(outputargs[5])

        if not success:
            if outputargs[3]:
                print("Failed to solve sudoku:", ("\n" if outputargs[4] else " "), getgridstr(start, outputargs[4]), sep="")
            return 1

        steps.append(dostep)

        for change in changes:

            if len(change[1]) == 1:
                grid[change[0]] = change[1]

                updategridparams(change[0])

            else:
                validdigs[change[0]] = change[1]

    if not verifysolution(grid):
        # Something must have gone wrong, the solution is incorrect

        print("ERROR")
        exit(1)

    if not filtergrid(outputargs[6], steps, start):
        return grid

    if output:
        if outputargs[0] == "":
            if outputargs[2]:
                print(getgridstr(start, outputargs[4]) + (" " if not outputargs[4] else "\n"), end="")

            print(getgridstr(grid, outputargs[4]), end="")

            if outputargs[1]:
                for step in steps:
                    print((" " if not outputargs[4] else "") + step, end="")
            print("")

        else:
            with open(outputargs[0], "a") as file:
                if outputargs[2]:
                    file.write(getgridstr(start, outputargs[4]) + (" " if not outputargs[4] else "\n"))

                file.write(getgridstr(grid, outputargs[4]))

                if outputargs[1]:
                    for step in steps:
                        file.write((" " if not outputargs[4] else "") + step)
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
            if i == len(args):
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
            if i == len(args):
                print("Invalid syntax: --allow requires ruleset")
                return 1

            allowedrules = args[i + 1]
            skipnext = True
        elif arg == "--disallow":
            if i == len(args):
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
            if i == len(args):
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