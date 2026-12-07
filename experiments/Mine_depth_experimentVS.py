import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
import numpy as np
import copy
from itertools import product

def seed_creator(rows,columns):
    # generate blobs as 2 and 3
    total_blocks = rows*columns
    probBlob1 = 5/256
    probBlob2 = 2/256
    probStone = (256-7)/256
    seed = np.random.choice([0,2,3],size=(rows,columns),p=[probStone,probBlob1,probBlob2])
    # populate with diamonds
    for i in range(len(seed)):
        for j in range(len(seed[0])):
            
            if seed[i,j] == 2:

                numD = 2

                if i == 0:

                    # Upper edge
                    seed[i, j] = 1
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if i == rows - 1:
                   
                    # Lower edge
                    seed[i, j] = 1
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if j == 0:
                  
                    # Left edge
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if j == columns - 1:

                    # Right edge
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if 0 < i < rows - 1 and 0 < j < columns - 1:

                    # Block is not on any edge        
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                
            elif seed[i,j] == 3:

                numD = 4

                if i == 0:

                    # Upper edge
                    seed[i, j] = 1
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if i == rows - 1:
                   
                    # Lower edge
                    seed[i, j] = 1
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if j == 0:
                  
                    # Left edge
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if j == columns - 1:

                    # Right edge
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])

                if 0 < i < rows - 1 and 0 < j < columns - 1:

                    # Block is not on any edge        
                    seed[i, j] = 1
                    seed[i+1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i+1, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i-1, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j-1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
                    seed[i, j+1] = np.random.choice([1,0],p=[numD/8,(8-numD)/8])
    return(seed)

def initialize_belief(rows,columns):
    belief_state = np.zeros((rows,columns,3))
    belief_state[:,:,0] = ((256-18)/256)
    belief_state[:,:,1] = (18/256)
    belief_state[:,:,2] = (0)
    return(belief_state)

def update_belief(state,seed):

    # get position and rows/columns
    x = state["xpos"]
    y = state["ypos"]
    rows, columns, _=state["belief"].shape

    state["belief"][x,y,:] = [0,0,1] # this automatically makes the point where the state is at a mined block with 100% certainty
    neighbors = [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]

    for i,j in neighbors:

        if 0<=i<rows and 0<=j<columns: # check for edges again
            # just update all the neighbors to be exactly what the seed is because I have 100% observability to the blocks right next to me
            if seed[i,j]==0:
                state["belief"][i,j,:]=[1,0,0]
            if seed[i,j]==1:
                state["belief"][i,j,:]=[0,1,0]
            if seed[i,j]==-1:
                state["belief"][i,j,:]=[0,0,1]

    return state

def get_avail_actions(state):

    avail_actions = []


    x = state["xpos"]
    y = state["ypos"]

    rows,columns,_=state["belief"].shape

    if state["durability"] <=0: # check if the durability is used up
        return avail_actions

    neighbors = [(x,y+1),(x+1,y),(x,y-1),(x-1,y)] # get coords of surrounding blocks

    for a in range(4): # a cooresponds to 0 through 3 actions which corresponds to the neighbor indices too
        i,j = neighbors[a] # get coords for a neighbor

        if 0<= i <rows and 0 <= j< columns: # check for if I am on an edge

            if state["belief"][i,j,2]==1: # if this neighbor is mined then I can move into it
                
                avail_actions.append(a+4) # adding four shifts the indices up to the move actions 
            else:
                avail_actions.append(a) # append the mine action if the neighbor is unmined

    # will return an array with possible actions as numbers
    return avail_actions

def reward(a,state):
    # determine which block type will be mined if any
    x = state["xpos"]
    y = state["ypos"]
    if a == 0:
        y+=1
    if a == 1:
        x+=1
    if a == 2:
        y-=1  
    if a == 3:
        x-=1

    if 0<=a<=3 :
    
        P_D = state["belief"][x,y,1]
        P_S = state["belief"][x,y,0]
        R = 10*P_D+0*P_S   # REWARD FOR DIAMOND IS 10, 0 for STONE

    else:
        R = -0.1       # MOVING REWARD
    return R

# -------------- CHAT GENERATED --------------- 
def initialize_optimal_belief(seed):
    rows, columns = seed.shape
    belief_state = np.zeros((rows,columns,3))
    for i in range(rows):
        for j in range(columns):
            if seed[i,j] == 0:
                belief_state[i,j,:] = [1,0,0]
            elif seed[i,j] == 1:
                belief_state[i,j,:] = [0,1,0]
            elif seed[i,j] == -1:
                belief_state[i,j,:] = [0,0,1]
    return belief_state
# ---------------------------------------------

def get_possible_futures(a,state):

    possible_futures = []

    new_state = copy.deepcopy(state)

    # if the action is a move action, all I need to do is change state's position values
    if 4<=a<=7:
        if a == 4:
            new_state["ypos"] +=1
        elif a==5:
            new_state["xpos"] +=1
        elif a==6:
            new_state["ypos"] -=1
        elif a==7:
            new_state["xpos"] -=1
    
        new_state["probability"]=1 # I know the user will move with 100% certainty so P=1 for Q eqn
        possible_futures.append(new_state) # append the new state
    
    # for a mine action, each mined block can reveal up to three new blocks
    # first check which way I am mining, then get all the combonation of what blocks could be revealed
    # also get the probability of this future using 
    else:
        # x and y are the mined block's coords, which depend on the action
        x = state["xpos"]
        y = state["ypos"]
        if a == 0:
            y+=1
        elif a ==1:
            x+=1
        elif a==2:
            y-=1
        elif a == 3:
            x-=1
        
        # first I need to check if a mine action is on the edge of the chunk, cause it'll affect possible futures
        # I can eliminate those possibilities with a for loop and if statement 
            
        rows, columns, _ = state["belief"].shape # this just gets my rows and columns without needed them as an input to the function
        # get all possible neighbors to the mined block
        neighbors = [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]

        revealed_blocks = [] # stores coords of observed block after action a
        for i,j in neighbors:
            if 0<=i<rows and 0<=j<columns: # this line excludes the blocks outside of seed from edges
                if 0 <state["belief"][i,j,1] < 1: # this checks for a non-definite distribution for diamond, meaning that block is uknown/unmined 
                    revealed_blocks.append((i,j))

        num_unk_blcks = len(revealed_blocks)
        obs = list(product([0, 1], repeat=num_unk_blcks)) # automatically generate all the combos of reveals for the revealed blocks

        for o in obs: # iterate through all the combos

            new_state = copy.deepcopy(state) # need to ensure nothing is overwritten

            P = 1.0 # define a probability that will change for each possible future appending

            for ind in range(num_unk_blcks): # iterate through 1 2 or 3 blocks

                i ,j =revealed_blocks[ind] # get the coords for this block
                blockType = o[ind] # get the 1 or 0 value for either stone or diamond
                P*=state["belief"][i,j,blockType] # mult probs
                if blockType == 1: # 1 for diamond 0 for stone - change probabilities in belief accordingly:
                    new_state["belief"][i,j,:] = [0,1,0]
                elif blockType ==0:
                    new_state["belief"][i,j,:] =[1,0,0] # 0 for third indices cause I already checked if it was mined or edge

            # now update my newstate for all variables
            new_state["probability"] = P
            new_state["xpos"]=x
            new_state["ypos"]=y
            new_state["durability"]-=1 # this is just for future possible states - not the actual state
            new_state["belief"][x,y,:] = [0,0,1] # make sure the state records that that block that was mined is set to state -1 with prob. 1
                
            possible_futures.append(new_state)

    return possible_futures

# ------------------------------------------------------ Experiment ------------------------------------------------------
import time
import csv
import os

rows = 16
columns = 16
gamma = 0.95
optimal = False  # False enables the partially observable agent (much slower at H=5)
num_seeds = 5
horizons = range(1, 6)
initial_durability = 100


def action_value(a, state, H):
    R = reward(a, state)
    if H == 1:
        return R
    return R + gamma * sum(
        future["probability"] * forward_search(future, H-1)
        for future in get_possible_futures(a, state)
    )


def forward_search(state, H):
    if H == 0 or state["durability"] <= 0:
        return 0
    return max((action_value(a, state, H) for a in get_avail_actions(state)), default=0)


def run_simulation(original_seed, H):
    seed = original_seed.copy()
    seed[0,0] = -1
    belief = initialize_optimal_belief(seed) if optimal else initialize_belief(rows, columns)
    state = {"xpos": 0, "ypos": 0, "durability": initial_durability,
             "belief": belief, "probability": 1.0}
    state = update_belief(state, seed)
    diamonds = 0
    iteration = 0
    start = time.perf_counter()
    while state["durability"] > 0 and iteration < rows*columns:
        iteration += 1
        avail_actions = get_avail_actions(state)
        Qvals = [action_value(a, state, H) for a in avail_actions]
        a = avail_actions[np.argmax(Qvals)]
        x, y = state["xpos"], state["ypos"]
        dx, dy = [(0,1),(1,0),(0,-1),(-1,0)][a % 4]
        x += dx
        y += dy
        if 0 <= a <= 3:
            if seed[x,y] == 1:
                diamonds += 1
            seed[x,y] = -1
            state["durability"] -= 1
        state["xpos"], state["ypos"] = x, y
        state = update_belief(state, seed)
        if iteration == 1 or iteration % 10 == 0 or state["durability"] == 0:
            print(f"  H={H} | Action {iteration} | Durability {state['durability']} | Diamonds {diamonds} | {time.perf_counter()-start:.1f}s", flush=True)
    return diamonds, iteration, initial_durability-state["durability"], time.perf_counter()-start


def main():
    results = []
    candidate = 0
    print(f"Starting {num_seeds*len(horizons)} runs | Oracle={optimal}", flush=True)
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "results", "depth", "5_maps")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "depth_results.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["seed", "available_diamonds", "H", "diamonds", "actions", "blocks_mined", "runtime_seconds"])
        for n in range(num_seeds):
            # Preserve original generator; skip seeds that trigger its existing edge bug.
            while True:
                seed_id = candidate
                candidate += 1
                np.random.seed(seed_id)
                try:
                    original_seed = seed_creator(rows, columns)
                except IndexError:
                    print(f"Skipping RNG seed {seed_id}: original generator edge error", flush=True)
                    continue
                if not np.isin(original_seed, [0,1]).all():
                    print(f"Skipping RNG seed {seed_id}: unresolved blob origins", flush=True)
                    continue
                break
            original_seed[0,0] = -1
            available = int(np.count_nonzero(original_seed == 1))
            row = [seed_id, available]
            for H in horizons:
                print(f"\nRun {n*len(horizons)+H}/{num_seeds*len(horizons)} | World {n+1}/{num_seeds} | RNG seed {seed_id} | H={H} | Available diamonds {available}", flush=True)
                diamonds, actions, mined, elapsed = run_simulation(original_seed, H)
                row.append(diamonds)
                writer.writerow([seed_id, available, H, diamonds, actions, mined, round(elapsed, 4)])
                f.flush()
                print(f"Finished: {diamonds} diamonds in {elapsed:.2f}s", flush=True)
            results.append(row)
    print("\nDIAMONDS COLLECTED")
    print(f"{'Seed':>8} {'Available':>10}" + ''.join(f"{'H='+str(H):>8}" for H in horizons))
    for row in results:
        print(f"{row[0]:>8} {row[1]:>10}" + ''.join(f"{v:>8}" for v in row[2:]))
    print(f"{'Mean':>8} {'':>10}" + ''.join(f"{v:>8.2f}" for v in np.mean([r[2:] for r in results], axis=0)))
    print("Detailed results saved to depth_results.csv")


if __name__ == "__main__":
    main()

