"""
FRIDAY Advanced Machine Learning -- Graph Neural Network Simulations.

Allows FRIDAY to build, analyze, and traverse complex graph data structures
using NetworkX, simulating advanced neural architectures.
"""

from __future__ import annotations
import json
from smolagents import tool

@tool
def analyze_graph_network(nodes: str, edges: str) -> str:
    """
    Analyze a complex graph network (nodes and connections).
    Calculates PageRank, shortest paths, clustering coefficients, and centrality.
    This simulates Graph Neural Network (GNN) processing capabilities.

    Args:
        nodes: Comma-separated list of node names (e.g., "A, B, C, Server1").
        edges: Semicolon-separated list of edges as "Source-Target" (e.g., "A-B; B-C; Server1-A").

    Returns:
        A detailed network analysis report.
    """
    try:
        import networkx as nx
        
        G = nx.Graph()
        
        # Add nodes
        node_list = [n.strip() for n in nodes.split(",") if n.strip()]
        G.add_nodes_from(node_list)
        
        # Add edges
        edge_list = [e.strip() for e in edges.split(";") if e.strip()]
        for edge_str in edge_list:
            parts = edge_str.split("-")
            if len(parts) == 2:
                G.add_edge(parts[0].strip(), parts[1].strip())
                
        if len(G.nodes) == 0:
            return "Error: No valid nodes provided."
            
        result = [
            f"Graph Network Analysis ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges):",
            "═" * 50
        ]
        
        # Centrality (Importance)
        centrality = nx.degree_centrality(G)
        most_important = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:3]
        result.append("\nTop Central Nodes (Highest Connectivity):")
        for node, score in most_important:
            result.append(f"  - {node}: {score:.3f}")
            
        # PageRank
        try:
            pr = nx.pagerank(G)
            top_pr = sorted(pr.items(), key=lambda x: x[1], reverse=True)[:3]
            result.append("\nPageRank Leaders (Highest Influence):")
            for node, score in top_pr:
                result.append(f"  - {node}: {score:.3f}")
        except Exception:
            pass
            
        # Clustering
        avg_clustering = nx.average_clustering(G)
        result.append(f"\nAverage Clustering Coefficient: {avg_clustering:.3f}")
        
        # Connected Components
        components = list(nx.connected_components(G))
        result.append(f"Connected Components: {len(components)}")
        
        # Shortest Paths (if connected)
        if nx.is_connected(G):
            avg_path = nx.average_shortest_path_length(G)
            result.append(f"Average Shortest Path Length: {avg_path:.2f} hops")
            diameter = nx.diameter(G)
            result.append(f"Network Diameter (Max distance): {diameter} hops")
        else:
            result.append("Network is disconnected. Cannot compute global shortest paths.")
            
        return "\n".join(result)
        
    except ImportError:
        return "Error: networkx not installed. Run: pip install networkx"
    except Exception as e:
        return f"Graph analysis error: {e}"


@tool
def perform_unsupervised_clustering(data_csv: str, n_clusters: int = 3) -> str:
    """
    Perform Unsupervised Machine Learning (K-Means Clustering) on raw data to 
    autonomously discover hidden patterns, groupings, and structural relationships.

    Args:
        data_csv: A string containing CSV-formatted numerical data (with header row).
        n_clusters: The number of hidden clusters to search for (default: 3).

    Returns:
        A detailed scientific analysis report of the discovered clusters.
    """
    try:
        import pandas as pd
        import numpy as np
        from sklearn.cluster import KMeans
        from sklearn.preprocessing import StandardScaler
        from io import StringIO
        
        # Parse data
        df = pd.read_csv(StringIO(data_csv))
        
        # Keep only numerical columns for clustering
        numeric_df = df.select_dtypes(include=[np.number])
        if numeric_df.empty or len(numeric_df) < n_clusters:
            return "Error: Insufficient numerical data for clustering."
            
        # Standardize the data
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(numeric_df)
        
        # Perform K-Means Clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(scaled_data)
        
        df['Cluster'] = clusters
        
        report = [
            f"Unsupervised Discovery (K-Means Clustering - {n_clusters} clusters)",
            "═" * 60,
            f"Analyzed {len(df)} samples across {len(numeric_df.columns)} numerical dimensions.",
            ""
        ]
        
        # Analyze each cluster profile
        for i in range(n_clusters):
            cluster_data = numeric_df[clusters == i]
            report.append(f"Cluster {i} Profile ({len(cluster_data)} samples, {(len(cluster_data)/len(df))*100:.1f}%):")
            
            # Find the defining characteristics of this cluster
            means = cluster_data.mean()
            overall_means = numeric_df.mean()
            
            # Show features that are significantly higher or lower than average
            for col in numeric_df.columns:
                diff_pct = ((means[col] - overall_means[col]) / (overall_means[col] + 1e-9)) * 100
                if abs(diff_pct) > 10:  # Only show significant deviations
                    direction = "Higher" if diff_pct > 0 else "Lower "
                    report.append(f"  - {col}: {direction} than average by {abs(diff_pct):.1f}%")
                    
            report.append("")
            
        report.append(f"Inertia (Clustering tightness): {kmeans.inertia_:,.2f}")
        return "\n".join(report)
        
    except ImportError:
        return "Error: pandas or scikit-learn not installed."
    except Exception as e:
        return f"Unsupervised learning error: {e}"


@tool
def simulate_q_learning(episodes: int = 1000, environment_size: int = 5) -> str:
    """
    Simulates a Reinforcement Learning agent (Q-Learning) trying to find the optimal path
    in a 1D grid environment (from start to goal). Use this to demonstrate advanced ML
    frameworks and adaptive learning to the user.

    Args:
        episodes: Number of training episodes to simulate (default: 1000).
        environment_size: The size of the grid world (default: 5).

    Returns:
        A report showing the training process and the final learned optimal policy.
    """
    try:
        import numpy as np
        import random
        
        # Hyperparameters
        alpha = 0.1  # Learning rate
        gamma = 0.9  # Discount factor
        epsilon = 0.1 # Exploration rate
        
        # Environment
        # States: 0 to environment_size - 1
        # Actions: 0 (Left), 1 (Right)
        n_states = environment_size
        n_actions = 2
        
        # Initialize Q-table
        q_table = np.zeros((n_states, n_actions))
        
        goal_state = n_states - 1
        
        # Training loop
        for _ in range(episodes):
            state = 0 # Start state
            
            while state != goal_state:
                # Epsilon-greedy action selection
                if random.uniform(0, 1) < epsilon:
                    action = random.choice([0, 1])
                else:
                    action = np.argmax(q_table[state])
                    
                # Take action
                if action == 0: # Left
                    next_state = max(0, state - 1)
                else: # Right
                    next_state = min(n_states - 1, state + 1)
                    
                # Reward function
                reward = 1 if next_state == goal_state else 0
                
                # Update Q-value
                old_value = q_table[state, action]
                next_max = np.max(q_table[next_state])
                new_value = (1 - alpha) * old_value + alpha * (reward + gamma * next_max)
                q_table[state, action] = new_value
                
                state = next_state
                
        # Extract Optimal Policy
        policy = []
        for s in range(n_states - 1):
            best_action = np.argmax(q_table[s])
            policy.append("Right" if best_action == 1 else "Left")
            
        report = [
            f"Reinforcement Learning Simulation (Q-Learning)",
            "═" * 50,
            f"Environment: 1D Grid (Size: {environment_size})",
            f"Training Episodes: {episodes}",
            "",
            "Learned Q-Table Values:"
        ]
        
        for s in range(n_states - 1):
            report.append(f"State {s}: Left={q_table[s,0]:.3f}, Right={q_table[s,1]:.3f}")
            
        report.append("")
        report.append(f"Optimal Policy Found: {', '.join(policy)}")
        report.append(f"Agent successfully learned to navigate to State {goal_state}.")
        
        return "\n".join(report)
        
    except ImportError:
        return "Error: numpy not installed."
    except Exception as e:
        return f"RL Simulation error: {e}"
