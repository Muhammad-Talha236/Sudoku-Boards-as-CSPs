
from collections import deque
import copy
import time



def board_from_string(s):
  
    lines = [l.strip() for l in s.strip().splitlines() if l.strip()]
    return [[int(ch) for ch in line] for line in lines]


def board_from_file(filename):
    with open(filename) as fh:
        return [[int(ch) for ch in line.strip()] for line in fh if line.strip()]


def print_board(board, title=""):
    if title:
        print(f"\n{'='*27}")
        print(f"  {title}")
        print(f"{'='*27}")
    for i, row in enumerate(board):
        if i % 3 == 0 and i != 0:
            print("-------+-------+-------")
        parts = []
        for j, val in enumerate(row):
            if j % 3 == 0 and j != 0:
                parts.append("|")
            parts.append(str(val) if val != 0 else ".")
        print(" ".join(parts))
    print()



def get_peers(row, col):
   
    peers = set()

    # Same row
    for c in range(9):
        if c != col:
            peers.add((row, c))

    # Same column
    for r in range(9):
        if r != row:
            peers.add((r, col))

    # Same 3×3 box
    br, bc = (row // 3) * 3, (col // 3) * 3
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if (r, c) != (row, col):
                peers.add((r, c))

    return peers


# Pre-compute peer sets once (they never change)
PEERS = {(r, c): get_peers(r, c) for r in range(9) for c in range(9)}


def init_domains(board):
    
    domains = {}
    for r in range(9):
        for c in range(9):
            if board[r][c] != 0:
                domains[(r, c)] = {board[r][c]}
            else:
                domains[(r, c)] = set(range(1, 10))
    return domains


# ─────────────────────────────────────────────────────────────
#  AC-3  (Arc Consistency Algorithm 3)
# ─────────────────────────────────────────────────────────────

def revise(domains, xi, xj):
  
    revised = False
    for val in list(domains[xi]):
        # No support: the only value in xj equals val → conflict
        if domains[xj] == {val}:
            domains[xi].discard(val)
            revised = True
    return revised


def ac3(domains):
   
    # Start with every directed arc in the constraint graph
    queue = deque()
    for cell in domains:
        for peer in PEERS[cell]:
            queue.append((cell, peer))

    while queue:
        xi, xj = queue.popleft()
        if revise(domains, xi, xj):
            if len(domains[xi]) == 0:
                return False, domains          # Empty domain → contradiction
            for xk in PEERS[xi]:
                if xk != xj:
                    queue.append((xk, xi))     # Re-examine incoming arcs

    return True, domains


# ─────────────────────────────────────────────────────────────
#  FORWARD CHECKING
# ─────────────────────────────────────────────────────────────

def forward_check(domains, var, value):
    
    for peer in PEERS[var]:
        if value in domains[peer]:
            domains[peer].discard(value)
            if len(domains[peer]) == 0:
                return False          # Early failure
    return True


# ─────────────────────────────────────────────────────────────
#  VARIABLE ORDERING  –  MRV (Minimum Remaining Values)
# ─────────────────────────────────────────────────────────────

def select_unassigned_variable(assignment, domains):
   
    unassigned = [v for v in domains if v not in assignment]
    return min(unassigned, key=lambda v: (len(domains[v]), v))


# ─────────────────────────────────────────────────────────────
#  BACKTRACKING SEARCH
# ─────────────────────────────────────────────────────────────

class Stats:
   
    def __init__(self):
        self.calls    = 0   # Number of times BACKTRACK was called
        self.failures = 0   # Number of times BACKTRACK returned failure


def backtrack(assignment, domains, stats):
    stats.calls += 1

    # ── Goal test ──────────────────────────────────────────
    if len(assignment) == 81:
        return assignment                         # All cells filled ✓

    # ── Choose next variable (MRV) ─────────────────────────
    var = select_unassigned_variable(assignment, domains)

    # ── Try each value in sorted order ─────────────────────
    for value in sorted(domains[var]):

        # Deep-copy so we can undo domain changes on failure
        new_domains = copy.deepcopy(domains)
        new_domains[var] = {value}

        # Forward checking: prune peers
        if forward_check(new_domains, var, value):

            # AC-3 propagation after the assignment
            consistent, new_domains = ac3(new_domains)

            if consistent:
                assignment[var] = value
                result = backtrack(assignment, new_domains, stats)
                if result is not None:
                    return result                 # Solution found ↑
                del assignment[var]              # Undo assignment

    # ── No value worked ────────────────────────────────────
    stats.failures += 1
    return None


# ─────────────────────────────────────────────────────────────
#  PUBLIC SOLVER ENTRY POINT
# ─────────────────────────────────────────────────────────────

def solve_sudoku(board):
  
    stats = Stats()
    t0 = time.time()

    domains = init_domains(board)

    # Step 1: AC-3 pre-processing
    consistent, domains = ac3(domains)
    if not consistent:
        return None, stats.calls, stats.failures, time.time() - t0

    # Step 2: Seed assignment with every cell reduced to a singleton
    #         (may already be fully solved by AC-3 alone for easy boards)
    assignment = {}
    for cell, dom in domains.items():
        if len(dom) == 1:
            assignment[cell] = next(iter(dom))

    # Step 3: Backtracking search
    result = backtrack(assignment, domains, stats)

    elapsed = time.time() - t0

    if result is None:
        return None, stats.calls, stats.failures, elapsed

    # Reconstruct board
    solved = [[0] * 9 for _ in range(9)]
    for (r, c), v in result.items():
        solved[r][c] = v

    return solved, stats.calls, stats.failures, elapsed


# ─────────────────────────────────────────────────────────────
#  VALIDATION HELPER
# ─────────────────────────────────────────────────────────────

def is_valid_solution(board):
   
    target = set(range(1, 10))
    # Rows
    for row in board:
        if set(row) != target:
            return False
    # Columns
    for c in range(9):
        if {board[r][c] for r in range(9)} != target:
            return False
    # Boxes
    for br in range(3):
        for bc in range(3):
            box = {board[br*3+r][bc*3+c] for r in range(3) for c in range(3)}
            if box != target:
                return False
    return True




# Easy board — from assignment specification (easy.txt)
EASY = """
004030050
609400000
005100489
000060930
300807002
026040000
453009600
000004705
090050200
"""

# Medium board
MEDIUM = """
530070000
600195000
098000060
800060003
400803001
700020006
060000280
000419005
000080079
"""

# Hard board
HARD = """
000000907
000420180
000705026
100904000
050000040
000507009
920108000
034059000
507000000
"""

# Very Hard board (classic AI benchmark puzzle)
VERY_HARD = """
005300000
800000020
070010500
400005300
010070006
003200080
060500009
004000030
000009700
"""

PUZZLES = [
    ("Easy",      EASY),
    ("Medium",    MEDIUM),
    ("Hard",      HARD),
    ("Very Hard", VERY_HARD),
]


# ─────────────────────────────────────────────────────────────
#  MAIN – run all four boards
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    results = []

    for name, puzzle_str in PUZZLES:
        board = board_from_string(puzzle_str)
        print_board(board, f"{name} – Input")

        solved, calls, failures, elapsed = solve_sudoku(board)

        if solved and is_valid_solution(solved):
            print_board(solved, f"{name} – Solution")
            print(f"  BACKTRACK calls   : {calls}")
            print(f"  BACKTRACK failures: {failures}")
            print(f"  Time              : {elapsed:.4f}s\n")
        else:
            print(f"  ✗ No solution found for {name}\n")

        results.append({
            "name": name,
            "input": board,
            "solved": solved,
            "calls": calls,
            "failures": failures,
            "elapsed": elapsed,
        })

    print("All puzzles complete.")
