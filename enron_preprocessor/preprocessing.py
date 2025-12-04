import networkx as nx
import kagglehub
import pandas as pd
import re
import os

# Download latest version of the Enron dataset
path = kagglehub.dataset_download("wcukierski/enron-email-dataset")

# Load in the Enron dataset as a pandas DataFrame
enron_dataset = pd.read_csv(f"{path}/emails.csv")

# Initialize sender and recipient lists
recipients_list = []

# Initialize adjacency graph
adjacencyGraph = {}

# Open the Enron internal employee email addresses
emailadresses = open("enron_preprocessor/enron_employees.txt", "r").readlines()
employee_emails = [email.strip() for email in emailadresses] # And clean them (remove newlines)

# Create the email graph of internal managers of Enron.
for message in enron_dataset['message']:
    header = message.split("\n\n")[0] # Take the header of the email

    # Take the sender email's address from the header
    # https://stackoverflow.com/questions/18493677/how-do-i-return-a-string-from-a-regex-match-in-python
    sender = re.search(r"^From:\s*(.+)", header, flags=re.MULTILINE)
    sender_email = sender.group(0).split(" ")[1]

    # Remove newlines and extra spaces from the header to correctly parse recipients
    header_no_newlines = re.sub(r"\n[ \t]+", " ", header)

    # Take the recipient email addresses from the header
    recipients = re.search(r"^To:\s*(.+)", header_no_newlines, flags=re.MULTILINE)

    # If there are no recipients, skip this email
    if recipients is None:
        continue
    
    # Get the recipient email addresses
    recipients_emails = recipients.group(1)
    updated_recipients = [] # Initialize list of cleaned recipient emails

    # For every recipient email address:
    for recipient in recipients_emails.split(","):
        recipient = recipient.strip() # Clean it
        if recipient != "": # If not none, add to cleaned list
            updated_recipients.append(recipient)
    for recipient in updated_recipients: # For every cleaned recipient email address:
        # Create adjacency graph
        if sender_email in employee_emails and recipient in employee_emails and sender_email != recipient:
            # Sort emailaddresses of sender and recipient alphabetically (undirected graph, does not maintain sender-recipient direction)
            email1, email2 = sorted([sender_email, recipient]) 
            if adjacencyGraph.get((email1, email2)) is not None:
                # If edge already exists, increment weight by 1
                adjacencyGraph[email1, email2] += 1
            else:
                # Else, create edge with weight 1
                adjacencyGraph[email1, email2] = 1

# Based on adjacency graph, create email graph with edges having weight >= 5
emailGraph = []
for edge, count in adjacencyGraph.items():
    # For every edge
    if count >= 5: # If weight >= 5
        if edge[0] != edge[1]: # If edges are not the same (no self-loops)
            emailGraph.append(edge) # Add edge to email graph

# Create a Pandas DataFrame for the email graph
graphDataframe = pd.DataFrame(emailGraph, columns=["sender", "recipient"])

# Concatenate together the sender and recipient columns into the the created Pandas DataFrame
everyone = pd.concat([graphDataframe["sender"], graphDataframe["recipient"]])

# Save the email graph to a CSV file
graphDataframe.to_csv("enron_email_graph.csv", index=False)

# Read in the email graph in NetworkX
enron_file = nx.read_edgelist('enron_email_graph.csv', delimiter=',', create_using=nx.Graph(), nodetype=str, data=False)

print("--- ORIGINAL GRAPH STATISTICS ---")
gcc = max(nx.connected_components(enron_file), key=len)
gccGraph = enron_file.subgraph(gcc)

print("Number of nodes in the full graph:", enron_file.number_of_nodes())
print("Number of edges in the full graph:", enron_file.number_of_edges())

print("Number of nodes in the giant component:", gccGraph.number_of_nodes())
print("Number of edges in the giant component:", gccGraph.number_of_edges())

print("Giant component statistics:")
print("Maximum degree:", max(dict(gccGraph.degree()).values()))
print("Minimum degree:", min(dict(gccGraph.degree()).values()))

# Calculate median degree
all_degrees = []
for deg in gccGraph.degree():
    all_degrees.append(deg)

sorted_degrees = sorted(all_degrees, key=lambda x: x[1])

num_of_degrees = len(sorted_degrees)
if num_of_degrees % 2 == 1:
    median_degree = sorted_degrees[num_of_degrees // 2][1]
else: 
    median_degree = (sorted_degrees[num_of_degrees // 2 - 1][1] + sorted_degrees[num_of_degrees // 2][1]) / 2
print("Median degree:", median_degree)

print("Average degree:", sum(dict(gccGraph.degree()).values()) / gccGraph.number_of_nodes())
print("Average clustering coefficient:", nx.average_clustering(gccGraph))
print("Diameter (approx.):", nx.diameter(gccGraph))

# Create a naively anonymized version of the email graph.
enron_graph = open("enron_email_graph.csv", "r") # Open email graph
naive_graph = open("naive_anonymized_enron_email_graph.edgelist", "w") # Naively anomymized graph
sender_recipient = enron_graph.readline() # Headers
enron_lines = enron_graph.readlines() # Enron data
naive_mapping = {}
last_id = 0
for line in enron_lines:
    # For every internal connection in the email graph:
    sender_recipient = line.strip().split(",")
    sender = sender_recipient[0]
    recipient = sender_recipient[1]
    if sender not in naive_mapping:
        # Assign ID to sender
        last_id += 1
        sender_id = last_id
        naive_mapping[sender] = sender_id
    if recipient not in naive_mapping:
        # Assign ID to recipient
        last_id += 1
        recipient_id = last_id
        naive_mapping[recipient] = recipient_id
    # Write the naively anonymized connection in the naively anonymized graph
    naive_graph.write(f"{naive_mapping[sender]} {naive_mapping[recipient]}\n")

# Close both files
naive_graph.close()
enron_graph.close()

# Read in the naively anonymized graph
mapping_file = open("enron_preprocessor/naive_anonymization_mapping.txt", "w")

# Create the mapping of the naively anonymization
# Email address -> ID, stored in naive_anonymization_mapping.txt in the enron_preprocessor folder
# Useful for analysis
for email, id in naive_mapping.items():
    mapping_file.write(f"{email},{id}\n")
mapping_file.close()

# Read in naively anonymized graph in NetworkX
enron_file = nx.read_edgelist('naive_anonymized_enron_email_graph.edgelist', delimiter=' ', create_using=nx.Graph(), nodetype=str, data=False)

# Take the largest weakly connected component
gcc = max(nx.connected_components(enron_file), key=len)
gccGraph = enron_file.subgraph(gcc)

# Statistics of naively anonymized graph giant component (used for experiments)
print()
print("--- NAIVELY ANONYMIZED GRAPH GIANT COMPONENT STATISTICS ---")
print("Number of nodes in the giant component:", gccGraph.number_of_nodes())
print("Number of edges in the giant component:", gccGraph.number_of_edges())

print("Maximum degree:", max(dict(gccGraph.degree()).values()))
print("Minimum degree:", min(dict(gccGraph.degree()).values()))

# Calculate median degree
all_degrees = []
for deg in gccGraph.degree():
    all_degrees.append(deg)

sorted_degrees = sorted(all_degrees, key=lambda x: x[1])

num_of_degrees = len(sorted_degrees)
if num_of_degrees % 2 == 1:
    median_degree = sorted_degrees[num_of_degrees // 2][1]
else: 
    median_degree = (sorted_degrees[num_of_degrees // 2 - 1][1] + sorted_degrees[num_of_degrees // 2][1]) / 2
print("Median degree:", median_degree)

print("Average degree:", sum(dict(gccGraph.degree()).values()) / gccGraph.number_of_nodes())
print("Average clustering coefficient:", nx.average_clustering(gccGraph))
print("Diameter (approx.):", nx.diameter(gccGraph))

# Show user that statistics of original graph and of naively anonymized graph are the same by showing their statistics

# Write the giant component of the naively anonymized graph to a new file
nx.write_edgelist(gccGraph, "datasets/giant_component_enron_email_graph.edgelist", data=False)

# Clean-up of intermediate files
os.remove("enron_email_graph.csv")
os.remove("naive_anonymized_enron_email_graph.edgelist")