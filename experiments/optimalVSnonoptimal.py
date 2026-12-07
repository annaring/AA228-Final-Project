import csv
import time
from pathlib import Path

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


# Experiment settings
rows = 16
columns = 16
gamma = 0.95
num_seeds = 100
initial_durability = 100
progress_every = 25

def run_simulation(world, optimal, progress=True):
    start = time.perf_counter()
    rows, columns = world.shape
    seed = world.copy()
    seed[0,0] = -1
    available = int(np.count_nonzero(seed == 1))
    diamonds = 0
    belief = initialize_optimal_belief(seed) if optimal else initialize_belief(rows,columns)
    state = {"xpos": 0, "ypos": 0, "durability": initial_durability, "belief": belief, "probability": 1.0}
    state = update_belief(state,seed)
    avail_actions = get_avail_actions(state)
    iter = 0
    while state["durability"]>0 and iter<rows*columns:
        iter+=1

        # determine optimal action with finite-horizon foward search

        Qvals1 = []

        for a1 in avail_actions:

            R1 = reward(a1,state)
            possible_futures1 = get_possible_futures(a1,state)
            sum1 = 0
            for future1 in possible_futures1:
            
                ad1 = get_avail_actions(future1)
                P1 = future1["probability"]
                Qvals2 = []
                for a2 in ad1:

                    R2 = reward(a2,future1)
                    possible_futures2 = get_possible_futures(a2,future1)
                    sum2 = 0
                    for future2 in possible_futures2:

                        ad2 = get_avail_actions(future2)
                        # define the probability of future2
                        P2 = future2["probability"]
                        Qvals3 = []

                        for a3 in ad2:

                            R3 = reward(a3,future2)
                            Q3 = R3 # terminal horizon H=3
                            Qvals3.append(Q3)

                        U2 = max(Qvals3,default=0) # default = 0 is for terminal branches
                        # now I need to sum probabilities of the elements of future with cooresponding U values
                    
                        sum2 += P2*U2

                    # use my sum to get Q for each action
                    Q2 = R2+gamma*sum2    
                    Qvals2.append(Q2)

                # now get the max of all those Q vals
                U1 = max(Qvals2,default=0)
                sum1 += P1*U1
        
            Q1 = R1+gamma*sum1
            Qvals1.append(Q1)

        # select the optimal action - the one with highest Q in the avialable actions
        action =avail_actions[np.argmax(Qvals1)]


    # ------------------------ Update the whole sim ------------------------

        a = action

        x = state["xpos"]
        y = state["ypos"]

        # now update my position depending on the action. Note all actions result in a movement because
        # I assume mining a block teleports the player to that blocks position - this models real minecraft in some way

        if a == 4 or a ==0:# move up or mine up
            y+=1
        elif a== 5 or a==1:# move right or mine right
            x+=1 
        elif a== 6 or a==2: #move down or mine down
            y+=-1 
        elif a== 7 or a ==3: #move left or mine left
            x+=-1

        # for a mining action, if the spot I move into was a diamond, I got a diamond
        if 0<=a<=3:
            if seed[x,y] ==1:
                diamonds +=1
            seed[x,y]=-1 # change state of block mined to -1
            state["durability"]-=1 # decrease durability only if its a minea action

        # now insert my updated pos into the state dictionary
        state["xpos"]=x
        state["ypos"]=y

        #now update the belief portion of my state
        state = update_belief(state,seed)
        # get the avail actions for new state
        # avail actions starts my loop above
        avail_actions = get_avail_actions(state)

        if progress and iter % progress_every == 0:
            print(f"  Action {iter} | Diamonds {diamonds} | Durability {state['durability']} | {time.perf_counter()-start:.2f}s", flush=True)
    elapsed = time.perf_counter()-start
    mined = initial_durability-state["durability"]
    return dict(diamonds=diamonds, available_diamonds=available, blocks_mined=mined, actions=iter, move_actions=iter-mined, durability_remaining=state["durability"], runtime_s=elapsed, diamonds_per_block=diamonds/mined if mined else 0, recovery_pct=100*diamonds/available if available else float('nan'), runtime_per_action_s=elapsed/iter if iter else 0, blocks_per_diamond=mined/diamonds if diamonds else float('nan'))

def write_csv(path, records):
    if records:
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)

def main():
    records, pairs = [], []
    rng_seed = 0
    skipped = 0
    start = time.perf_counter()
    folder = Path(__file__).resolve().parent.parent/'results'/'oracle_comparison'
    folder.mkdir(parents=True, exist_ok=True)
    while len(pairs) < num_seeds:
        candidate = rng_seed
        rng_seed += 1
        np.random.seed(candidate)
        try:
            world = seed_creator(rows,columns)
        except IndexError:
            skipped += 1
            print(f"Skipping RNG seed {candidate}: generator boundary error", flush=True)
            continue
        if not np.isin(world,[0,1]).all():
            skipped += 1
            print(f"Skipping RNG seed {candidate}: unresolved blob origins", flush=True)
            continue
        pair = {"world":len(pairs)+1,"rng_seed":candidate}
        for optimal in (True,False):
            print(f"Run {len(records)+1}/{2*num_seeds} | World {len(pairs)+1}/{num_seeds} | RNG seed {candidate} | H=3 | optimal={optimal}",flush=True)
            result = run_simulation(world,optimal)
            records.append({"world":len(pairs)+1,"rng_seed":candidate,"H":3,"optimal":optimal,**result})
            prefix = 'oracle_' if optimal else 'pomdp_'
            pair.update({prefix+k:v for k,v in result.items()})
            write_csv(folder/'oracle_comparison_runs.csv',records)
            print(f"  Finished: {result['diamonds']} diamonds / {result['available_diamonds']} available | {result['runtime_s']:.3f}s",flush=True)
        pair['oracle_minus_pomdp_diamonds'] = pair['oracle_diamonds']-pair['pomdp_diamonds']
        pairs.append(pair)
        write_csv(folder/'oracle_comparison_paired.csv',pairs)
        summary=[]
        for optimal in (True,False):
            group=[r for r in records if r['optimal']==optimal]
            for metric in result:
                values=np.array([r[metric] for r in group],dtype=float)
                values=values[np.isfinite(values)]
                summary.append(dict(optimal=optimal,H=3,metric=metric,n=len(values),mean=np.mean(values) if len(values) else float('nan'),std=np.std(values,ddof=1) if len(values)>1 else float('nan'),minimum=min(values) if len(values) else float('nan'),maximum=max(values) if len(values) else float('nan')))
        write_csv(folder/'oracle_comparison_summary.csv',summary)
        elapsed=time.perf_counter()-start
        print(f"Completed {len(pairs)}/{num_seeds} pairs | elapsed {elapsed:.1f}s | estimated remaining {elapsed/len(pairs)*(num_seeds-len(pairs)):.1f}s",flush=True)
    print('\nFINAL AVERAGES (sample standard deviations in summary CSV)')
    for r in summary:
        print(f"optimal={str(r['optimal']):5} | {r['metric']:25} | mean={r['mean']:.4f} | std={r['std']:.4f}")
    print(f"Mean paired diamond difference (oracle - POMDP): {np.mean([p['oracle_minus_pomdp_diamonds'] for p in pairs]):.3f}")
    print(f"Skipped generator seeds: {skipped} | Total elapsed: {time.perf_counter()-start:.2f}s")

if __name__ == '__main__':
    main()

