# 1. Build the Docker image
docker build -t spring-batch-launch-optimizer .

# 2. Run the container with mounted volumes
docker run --name spring-batch-launch-optimizer --rm -it -v "$(pwd)":/task -w /app spring-batch-launch-optimizer:local bash

# 3. Inside the container, copy solution files to /app
bash /task/solution.sh

# 4. Run the test suite
export TEST_DIR=/task/tests
bash /task/run-tests.sh