# Bash Build Matrix Task

This task requires creating a portable Bash build script for a CMake-based C/C++ repository that runs a comprehensive compiler and sanitizer matrix build.

## Setup

### Environment Variables

This task uses several environment variables for Docker configuration. A `.env.example` file is provided with all required variables and their default values.

To configure the environment:

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and customize the values as needed for your environment.

3. The `docker-compose.yaml` file will automatically use the values from `.env`, or fall back to the defaults specified in the compose file if variables are unset.

### Environment Variables

- `T_BENCH_TASK_DOCKER_CLIENT_IMAGE_NAME`: Docker image name for the client container (default: `bash-build-matrix-client`)
- `T_BENCH_TASK_DOCKER_CLIENT_CONTAINER_NAME`: Docker container name for the client container (default: `bash-build-matrix-client-container`)
- `T_BENCH_TEST_DIR`: Directory path inside the container where tests are located (default: `/tests`)
- `T_BENCH_TASK_LOGS_PATH`: Host path where task logs will be stored (default: `./logs`)
- `T_BENCH_CONTAINER_LOGS_PATH`: Container path where task logs will be mounted (default: `/app/logs`)
- `T_BENCH_TASK_AGENT_LOGS_PATH`: Host path where agent logs will be stored (default: `./agent-logs`)
- `T_BENCH_CONTAINER_AGENT_LOGS_PATH`: Container path where agent logs will be mounted (default: `/app/agent-logs`)

All variables have sensible defaults in `docker-compose.yaml`, so the task will work even if `.env` is not configured.

## Running the Task

See the main repository README for instructions on running tasks using the Terminal-Bench harness.

