# QuickCart - Environment Setup

## Project Information

- Hackathon: HCL Model Hackathon - Day 05
- Project: QuickCart PySpark Data Engineering
- Contributor: Deekshith R
- Role: Acting Team Leader and Lead PySpark ETL Engineer
- Date: 25 December 2026

## Development Environment

| Component | Version |
|---|---|
| Operating System | macOS |
| IDE | Visual Studio Code |
| Python | 3.11.18 |
| Java | OpenJDK 17.0.20.1 |
| PySpark | 3.5.3 |
| Apache Spark | 3.5.3 |
| Git | 2.50.1 |
| Spark Master | local[2] |

## Virtual Environment

Create and activate the Python environment:

```bash
python3.11 -m venv venv
source venv/bin/activate
```

## Dependencies

```bash
python -m pip install pyspark==3.5.3 pandas==2.2.3 numpy==1.26.4 pyarrow==18.1.0 faker==33.1.0 pytest==8.3.4
```

## Java and Spark Configuration

```bash
export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
export PATH="$JAVA_HOME/bin:$PATH"
export PYSPARK_PYTHON="$(which python)"
export PYSPARK_DRIVER_PYTHON="$(which python)"
export SPARK_LOCAL_IP=127.0.0.1
```

## Environment Validation

| Validation | Result |
|---|---|
| Python execution | PASS |
| Java runtime | PASS |
| SparkSession initialization | PASS |
| Local Spark execution | PASS |
| Expected test records | 1000 |
| Actual test records | 1000 |
| Overall result | PASS |

## Troubleshooting

### Java Runtime Detection

The macOS java_home utility could not locate the
Homebrew Java installation.

Resolution: JAVA_HOME was configured explicitly
using the Homebrew OpenJDK 17 installation path.

### Native Hadoop Warning

Spark reported that the native Hadoop library
was unavailable and used built-in Java classes.

The warning did not prevent successful execution
of the local Spark validation workload.

### Python Compatibility

Python 3.11 was selected instead of Python 3.14
to reduce dependency compatibility risks.

## Execution Evidence

- [Repository Setup](screenshots/Deekshith/01_Repository_Setup.png)
- [Python and Java Environment](screenshots/Deekshith/02_Python_Java_Environment.png)
- [PySpark Environment Test](screenshots/Deekshith/03_PySpark_Environment_Test.png)
- [Environment Execution Log](../logs/environment_test.log)

## Limitations

The validation was performed in local Spark mode.
Distributed cluster performance has not been tested.
Environment variables are configured per terminal session.

## Conclusion

The local development environment has been
successfully validated and is ready for PySpark
dataset processing and ETL development.
