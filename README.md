# References
Anonet
Hay et Al.
Link Pred
Network X


* Create and activate a virtual environment.
* Install dependencies `requirements.txt`

* Before running experiments, first, download the Enron dataset and preprocess it.
* From the root folder, run:
  ```bash
  python3 enron_preprocessor/preprocessing.py
  ```
* Now, you are ready to run the experiments.
* Make the Bash script executable:
  ```bash
  chmod +x run_all_experiments.sh
  ```
* Run it: 
  ```bash
  ./run_all_experiments.sh
  ```
  * Execute all experiments on datasets in /datasets
  * Save results to CSV files
  * Automatically generate plots


