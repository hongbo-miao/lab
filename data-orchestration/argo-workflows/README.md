# Argo Workflows

## Core Idea

Argo Workflows runs jobs that have several steps and then end. Each step is a container in its own Kubernetes pod. It is not a deployment tool: [Argo CD](https://argo-cd.readthedocs.io/) is.

| Tool | Question it answers | Runs |
| --- | --- | --- |
| Argo CD | Does the cluster match Git? | Forever |
| Argo Workflows | Did all steps of this job finish, in the right order? | Until the job is done |

This folder has three jobs, which are good reasons to use Argo Workflows and have nothing to do with deployment.

## Setup

```sh
brew install argo kind tilt
just kind-up
just tilt-up
```

Tilt installs Argo Workflows, builds the images, and builds them again when their code changes. It keeps running, so use a second terminal for the examples. Wait until everything in Tilt is green, then open <https://localhost:2746> to watch the graphs. The browser warns about the certificate, because the server made its own.

## Example 1: Train a Model

```mermaid
flowchart LR
    A[prepare-data] --> B1[try-gamma 0.0001]
    A --> B2[try-gamma 0.001]
    A --> B3[try-gamma 0.01]
    A --> B4[try-gamma 0.1]
    B1 & B2 & B3 & B4 --> C[train-best]
    C -->|accurate enough?| D[publish]
```

The model reads handwritten digits. `gamma` is a setting that nobody knows the best value of, so four pods try four values at the same time.

```sh
just train-model
just logs
```

```text
gamma 0.0001: 96.4% on validation data
gamma 0.001: 98.6% on validation data
gamma 0.01: 81.6% on validation data
gamma 0.1: 10.0% on validation data
Best gamma 0.001: 99.2% on test data
```

Now ask for more than the model can do. The workflow still succeeds, but does not publish:

```sh
just train-model 0.999
```

```text
✔ train-best
○ publish     when '0.9917 >= 0.999' evaluated false
```

**Use it for this because** the steps depend on each other, some run in parallel, and the last one depends on a result. In real training, `prepare-data` could ask for a lot of memory and `try-gamma` for a GPU, and each pod gives it back when it ends.

## Example 2: Process Recordings Every Night

```mermaid
flowchart LR
    A[list-recordings] --> B1[compress recording-1]
    A --> B2[compress recording-2]
    A --> B3[compress ...]
    A --> B4[compress recording-8]
    B1 & B2 & B3 & B4 --> C[report]
    C --> D[notify]
```

Nobody knows how many recordings there are until the first step lists them. Then each recording gets its own pod, at most four at once.

```sh
just process-recordings
just process-recordings 20
```

### When One Recording Is Broken

This is the best reason to use a workflow instead of a script:

```sh
just corrupt-recording recording-5
just process-recordings
```

Argo tries `recording-5` three times and gives up. The other seven still finish, and `notify` reports the failure:

```text
✔ compress(3:recording-4)
✖ compress(4:recording-5)      No more retries left
✔ compress(5:recording-6)
```

Repair it, and retry:

```sh
just repair-recording
just retry
```

Only `recording-5` and the steps after it run. The seven finished recordings are kept.

### Every Night

```sh
just schedule-nightly
just run-nightly
```

`schedule-nightly` starts the same workflow at 2 AM, and `run-nightly` starts it now. `just unschedule-nightly` stops it, and also deletes its past runs.

### Results

Eight recordings, one run each on a 4-core machine:

| Run | Time |
| --- | --- |
| One pod at a time | 144 s |
| Four pods at a time | 73 s |
| Retry after one broken recording | 30 s |

## Example 3: Rust and Python in One Job

```mermaid
flowchart LR
    A1[record aircraft 1] --> B1[count-cycles<br>Rust]
    A2[record aircraft 2] --> B2[count-cycles<br>Rust]
    A3[record ...] --> B3[count-cycles<br>Rust]
    B1 & B2 & B3 --> C[find-unusual-flights<br>Python]
```

A wing bends a little with every gust, and each bend wears out the metal. This job reads the stress that sensors measured on four aircraft, 72 million samples in total, and lists the flights after which the wing should be inspected first.

```sh
just inspect-flights
just logs
```

```text
Rust: 18000000 samples in 0.32 s
Inspect these 8 of 200 flights first:
  aircraft 1, flight 16: largest stress range 168 MPa, damage 11.7x the usual
  aircraft 4, flight 49: largest stress range 161 MPa, damage 9.4x the usual
  ...
```

The recordings are simulated, with one storm and one hard landing per aircraft. The job finds all eight.

Each language does what it is good at:

- **Rust counts the stress cycles.** The [rainflow method](https://en.wikipedia.org/wiki/Rainflow-counting_algorithm) looks at every sample, and each step depends on the one before, so NumPy cannot do it all at once
- **Python finds the unusual flights.** It has only 200 rows left to read, and scikit-learn and Matplotlib do the work in a few lines

`just compare-languages` counts one aircraft, 18 million samples, with the same algorithm in both:

| Language | Time |
| --- | --- |
| Rust | 0.34 s |
| Python | 5.4 s |

The Rust image is 44 MB, and the Python image is 693 MB. Neither needs the other language, and the steps only share CSV files.

At this size, starting the pods takes longer than counting in either language. Rust pays off with more data: for 10,000 hours of flight, the counting would take about 1 minute instead of 18.

## When to Use It

| Job | Use |
| --- | --- |
| Train, compare and publish models | Argo Workflows |
| Process many files, each in its own pod | Argo Workflows |
| Nightly job with several steps | Argo Workflows |
| Build and test code in your own cluster | Argo Workflows, if GitHub Actions does not fit |
| One script every night | Kubernetes `CronJob` |
| Keep a web server running | Kubernetes `Deployment` |
| Deploy what is in Git | Argo CD |
| Many steps of less than a second | One script. Starting a pod takes a few seconds |
| Business process inside an app, such as an order | [Temporal](../temporal) |
| Data pipelines written in Python | [Prefect](../hm-prefect), Dagster or [Airflow](../hm-airflow) |

A quick test: if the job **ends**, has **several steps**, and each step can be **a container**, Argo Workflows fits.

### Compared to Prefect and Dagster

| Tool | A step is | Best for |
| --- | --- | --- |
| Prefect | A Python function | Python pipelines that also run on a laptop |
| Dagster | Code that produces a data asset, such as a table | Knowing which data is fresh and where it came from |
| Argo Workflows | A container | Jobs on Kubernetes, with nothing else to run |

All three can run steps in other languages. Dagster does it with [Pipes](https://docs.dagster.io/guides/dagster-pipes), which can start a Kubernetes pod too, but the pipeline around it is Python. In Argo Workflows, the pipeline is a Kubernetes resource, so there is no Python code to deploy. The price is more YAML, a Kubernetes cluster even for testing, and no knowledge of the data, only of whether each container finished.

### Together with Argo CD

Argo CD can deploy the files in `workflows/`, and Argo Workflows runs them.

## Where to Start Reading

1. `workflows/train-model.yaml`: order, parallel steps, passing files, a condition
2. `workflows/process-recordings.yaml`: a list only known at run time, retries, a limit, a final step
3. `workflows/process-recordings-nightly.yaml`: a schedule
4. `workflows/inspect-flights.yaml`: two languages, a workflow inside a workflow, a folder of files from parallel steps
