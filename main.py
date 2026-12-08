import json
import heapq
from itertools import permutations

#loading JSON file
with open("graph.json", "r") as file:
    data = json.load(file)


# making the edges bidirectional
graph = {node: {} for node in data["Nodes"]}
for edge in data["edges"]:
    u,v = edge["from"],edge["to"]
    metrics = {"distance": edge["distance"],"cost": edge["cost"]}
    graph[u][v] = metrics
    graph[v][u] = metrics

   

#Using DFS to ensure a fully connected graph
def verify_entire_network(graph):
    all_nodes = set(graph.keys())

    # testing for every node
    for start_node in graph:
        visited = set()

        def dfs_walk(current):
            visited.add(current)
            for neighbor in graph[current]:
                if neighbor not in visited:
                    dfs_walk(neighbor)

        dfs_walk(start_node)

        missing = all_nodes - visited
        if missing:
            print(f"[BACKEND ERROR] '{start_node}' cannot reach: {missing}")
            return False

    print(f"[BACKEND OK] All {len(graph)} stops can reach every other stop.")
    return True


#runs automatically before any user prompt 
if not verify_entire_network(graph):
    exit("Fix disconnected nodes in graph.json before running the route finder.")



#DFS to find alternative routes (upto two midstops)

def find_alternative_routes(graph, start, destination, mid_stops=None, max_hops=3):

    if start not in graph or destination not in graph:
        return []
    
    if mid_stops is None:
        mid_stops = []

    routes = []

    def dfs(current, visited, path, total_dist, total_cost):
        # 1. Reached the destination
        if current == destination:
            # Verify that EVERY requested mid-stop appears in this path
            if all(stop in path for stop in mid_stops):
                routes.append({
                    "path": list(path),
                    "distance": round(total_dist, 2),
                    "cost": total_cost
                })
            return

        # 2. Stop diving deeper after max_hops (3 roads = up to 2 mid-stops)
        if len(path) - 1 >= max_hops:
            return

        # 3. Explore unvisited neighbors
        for neighbor, edge_data in graph[current].items():
            if neighbor not in visited:
                visited.add(neighbor)
                path.append(neighbor)

                dfs(
                    neighbor,
                    visited,
                    path,
                    total_dist + edge_data["distance"],
                    total_cost + edge_data["cost"]
                )

                # Backtrack
                path.pop()
                visited.remove(neighbor)

    dfs(start, {start}, [start], 0.0, 0)
    routes.sort(key=lambda r: r["distance"])
    return routes






#Core djikstra's algorithm to find shortest path 
def dijkstra(graph, start, destination, weight_type="distance"):
    if start not in graph or destination not in graph:
        return float("inf"), []

    pq = [(0, start, [start])]
    best_weights = {node: float("inf") for node in graph}
    best_weights[start] = 0

    while pq:
        current_weight, current_node, path = heapq.heappop(pq)

        if current_node == destination:
            return round(current_weight, 2), path

        if current_weight > best_weights[current_node]:
            continue

        for neighbor, edge_data in graph[current_node].items():
            new_weight = current_weight + edge_data[weight_type]
            if new_weight < best_weights[neighbor]:
                best_weights[neighbor] = new_weight
                heapq.heappush(pq, (new_weight, neighbor, path + [neighbor]))

    return float("inf"), []


#Djisktra's algotithm for finding best route with mid stops
def find_optimal_route(graph, start, destination, mid_stops=None, weight_type="distance"):
    if mid_stops is None:
        mid_stops = []

    best_total_weight = float("inf")
    best_full_path = []
 
    for order in permutations(mid_stops):
        waypoints = [start] + list(order) + [destination]
        total_weight = 0
        full_path = [start]
        possible = True

         
        for i in range(len(waypoints) - 1):
            leg_weight, leg_path = dijkstra(graph, waypoints[i], waypoints[i + 1], weight_type)
            if not leg_path:
                possible = False
                break
            total_weight += leg_weight
            # Append leg_path[1:] so the mid-stop isn't duplicated twice
            full_path.extend(leg_path[1:])

        if possible and total_weight < best_total_weight:
            best_total_weight = round(total_weight, 2)
            best_full_path = full_path

    return best_total_weight, best_full_path






# User Input Section
print("\nAvailable Bus Stops:")
for stop in graph:
    print(" -", stop)

start = input("\nEnter START stop: ").strip()
destination = input("Enter DESTINATION stop: ").strip()

if start not in graph or destination not in graph:
    print("Invalid start or destination stop.")
elif start == destination:
    print("You are already at your destination!")
else:
    # Ask upto 2 mid-stops
    mid_input = input("Enter up to 2 MID-STOPS separated by comma (or 'no' to skip): ").strip()

    if mid_input.lower() == "no" or mid_input == "":
        mid_stops = []
    else:
        mid_stops = [s.strip() for s in mid_input.split(",") if s.strip()]
        if len(mid_stops) > 2:
            print("Maximum 2 mid-stops allowed. Using the first 2 only.")
            mid_stops = mid_stops[:2]
        if any(s not in graph or s in (start, destination) for s in mid_stops):
            print("Invalid mid-stop entered. Proceeding without mid-stops.")
            mid_stops = []

    # Ask user preference: shortest distance or cheapest fare
    choice = input("Optimize for (1) Shortest Distance or (2) Cheapest Cost? Enter 1 or 2: ").strip()

    if choice == "2":
        best_cost, optimal_path = find_optimal_route(graph, start, destination, mid_stops, weight_type="cost")
        print(f"\nCheapest Route (₹{best_cost}): {' -> '.join(optimal_path)}")
    else:
        best_dist, optimal_path = find_optimal_route(graph, start, destination, mid_stops, weight_type="distance")
        print(f"\nShortest Route ({best_dist} km): {' -> '.join(optimal_path)}")

    # Run DFS for alternative multi-stop routes
    alternatives = find_alternative_routes(graph, start, destination, mid_stops=mid_stops, max_hops=3)

    # Sorting based on Cost or distance
    sort_key = "cost" if choice == "2" else "distance"
    alternatives.sort(key=lambda r: r[sort_key])
    top_alternatives = alternatives[:5]

    print(f"\nTop {len(top_alternatives)} Alternative Routes (out of {len(alternatives)} found within 3 hops):")
     
    if not top_alternatives:
        print("  No alternative routes found within 3 hops.")
    else:
        for i, r in enumerate(top_alternatives, start=1):
            print(f"  {i}. {' -> '.join(r['path'])}  |  {r['distance']} km  |  ₹{r['cost']}")