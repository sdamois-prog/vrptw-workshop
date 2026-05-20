from itertools import permutations
import time
 

def solve_hamiltonian_circuit(distance_matrix):
    print("   Count ...... permutation ........ Cost")
    n = len(distance_matrix)
    start = 0
    k_iter = 0
    best_route = None
    best_cost = float("inf")
    for perm in permutations(range(1, n)):
        route = (start,) + perm + (start,)
        cost = 0
        for i in range(len(route) - 1):
            cost += distance_matrix[route[i]][route[i + 1]]
        
        if cost < best_cost:
            sk_iter = ("%8d" % k_iter)
            print(sk_iter,perm,cost)
            best_cost = cost
            best_route = route
        k_iter += 1
    print("Total enumerations = ", f"{k_iter:,}")
    return best_route, best_cost

# run some test problems 

print("Customers = 9")
start = time.time()

distance_matrix = [
    [0,4,8,6,7,3,9,5,6],
    [4,0,5,7,3,6,4,8,5],
    [8,5,0,4,6,7,3,5,8],
    [6,7,4,0,5,8,6,3,4],
    [7,3,6,5,0,4,7,6,3],
    [3,6,7,8,4,0,5,7,6],
    [9,4,3,6,7,5,0,4,5],
    [5,8,5,3,6,7,4,0,4],
    [6,5,8,4,3,6,5,4,0]
]

route, cost = solve_hamiltonian_circuit(distance_matrix)

print("Best route:", route)
print("Total cost:", cost)
print("End")
end = time.time()
print("Time = %6.3f seconds" % (end - start))

print("Customers = 10")
start = time.time()

distance_matrix = [
    [0,4,8,6,7,3,9,5,6,4],
    [4,0,5,7,3,6,4,8,5,7],
    [8,5,0,4,6,7,3,5,8,6],
    [6,7,4,0,5,8,6,3,4,5],
    [7,3,6,5,0,4,7,6,3,4],
    [3,6,7,8,4,0,5,7,6,3],
    [9,4,3,6,7,5,0,4,5,6],
    [5,8,5,3,6,7,4,0,4,5],
    [6,5,8,4,3,6,5,4,0,2],
    [4,7,6,5,4,3,6,5,2,0]
]

route, cost = solve_hamiltonian_circuit(distance_matrix)

print("Best route:", route)
print("Total cost:", cost)
print("End")
end = time.time()
print("Time = %6.3f seconds" % (end - start))

######## 11 customers
print("Customers = 11")
start = time.time()
distance_matrix = [
[0,4,8,6,7,3,9,5,6,4,7],
[4,0,5,7,3,6,4,8,5,7,6],
[8,5,0,4,6,7,3,5,8,6,4],
[6,7,4,0,5,8,6,3,4,5,7],
[7,3,6,5,0,4,7,6,3,4,5],
[3,6,7,8,4,0,5,7,6,3,6],
[9,4,3,6,7,5,0,4,5,6,4],
[5,8,5,3,6,7,4,0,4,5,6],
[6,5,8,4,3,6,5,4,0,2,5],
[4,7,6,5,4,3,6,5,2,0,6],
[7,6,4,7,5,6,4,6,5,6,0]
]

route, cost = solve_hamiltonian_circuit(distance_matrix)

print("Best route:", route)
print("Total cost:", cost)
print("End")
end = time.time()
print("Time = %6.3f seconds" % (end - start))

'''
####### 12 customers

print("Customers = 12")
start = time.time()
distance_matrix = [
[0,4,8,6,7,3,9,5,6,4,7,8],
[4,0,5,7,3,6,4,8,5,7,6,5],
[8,5,0,4,6,7,3,5,8,6,4,7],
[6,7,4,0,5,8,6,3,4,5,7,6],
[7,3,6,5,0,4,7,6,3,4,5,6],
[3,6,7,8,4,0,5,7,6,3,6,5],
[9,4,3,6,7,5,0,4,5,6,4,6],
[5,8,5,3,6,7,4,0,4,5,6,4],
[6,5,8,4,3,6,5,4,0,2,5,6],
[4,7,6,5,4,3,6,5,2,0,6,5],
[7,6,4,7,5,6,4,6,5,6,0,3],
[8,5,7,6,6,5,6,4,6,5,3,0]
]

route, cost = solve_hamiltonian_circuit(distance_matrix)

print("Best route:", route)
print("Total cost:", cost)
print("End")
end = time.time()
print("Time = %6.3f seconds" % (end - start))

####### 13 customers
print("Customers = 13")
distance_matrix = [
[0,4,8,6,7,3,9,5,6,4,7,8,5],
[4,0,5,7,3,6,4,8,5,7,6,5,7],
[8,5,0,4,6,7,3,5,8,6,4,7,6],
[6,7,4,0,5,8,6,3,4,5,7,6,5],
[7,3,6,5,0,4,7,6,3,4,5,6,4],
[3,6,7,8,4,0,5,7,6,3,6,5,7],
[9,4,3,6,7,5,0,4,5,6,4,6,5],
[5,8,5,3,6,7,4,0,4,5,6,4,5],
[6,5,8,4,3,6,5,4,0,2,5,6,4],
[4,7,6,5,4,3,6,5,2,0,6,5,4],
[7,6,4,7,5,6,4,6,5,6,0,3,5],
[8,5,7,6,6,5,6,4,6,5,3,0,4],
[5,7,6,5,4,7,5,5,4,4,5,4,0]
]

route, cost = solve_hamiltonian_circuit(distance_matrix)

print("Best route:", route)
print("Total cost:", cost)
print("End")
end = time.time()
print("Time = %6.3f seconds" % (end - start))

######### 20 customers (This is intractaBLE!)

distance_matrix = [
[0,4,8,6,7,3,9,5,6,4,7,8,5,6,9,4,7,5,8,6],
[4,0,5,7,3,6,4,8,5,7,6,5,7,4,8,6,5,7,4,6],
[8,5,0,4,6,7,3,5,8,6,4,7,6,5,7,8,4,6,5,7],
[6,7,4,0,5,8,6,3,4,5,7,6,5,4,6,7,5,4,6,5],
[7,3,6,5,0,4,7,6,3,4,5,6,4,7,5,6,4,7,5,4],
[3,6,7,8,4,0,5,7,6,3,6,5,7,6,4,5,6,4,7,5],
[9,4,3,6,7,5,0,4,5,6,4,6,5,7,6,5,7,6,5,6],
[5,8,5,3,6,7,4,0,4,5,6,4,5,6,7,5,6,4,5,6],
[6,5,8,4,3,6,5,4,0,2,5,6,4,5,6,4,5,6,4,5],
[4,7,6,5,4,3,6,5,2,0,6,5,4,6,5,4,6,5,4,6],
[7,6,4,7,5,6,4,6,5,6,0,3,5,4,6,5,4,6,5,4],
[8,5,7,6,6,5,6,4,6,5,3,0,4,5,6,4,5,6,4,5],
[5,7,6,5,4,7,5,5,4,4,5,4,0,3,5,6,4,5,6,4],
[6,4,5,4,7,6,7,6,5,6,4,5,3,0,4,5,6,4,5,6],
[9,8,7,6,5,4,6,7,6,5,6,6,5,4,0,3,5,6,4,5],
[4,6,8,7,6,5,5,5,4,4,5,4,6,5,3,0,4,5,6,4],
[7,5,4,5,4,6,7,6,5,6,4,5,4,6,5,4,0,3,5,6],
[5,7,6,4,7,4,6,4,6,5,6,6,5,4,6,5,3,0,4,5],
[8,4,5,6,5,7,5,5,4,4,5,4,6,5,4,6,5,4,0,3],
[6,6,7,5,4,5,6,6,5,6,4,5,4,6,5,4,6,5,3,0]
]
'''
