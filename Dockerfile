FROM continuumio/miniconda3:latest

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV LANG=C.UTF-8

WORKDIR /app

# Copy conda.yaml and create environment
COPY my-rsb-robot/conda.yaml /tmp/conda.yaml
RUN conda env create -f /tmp/conda.yaml -n robot-env && \
    conda clean -afy

# Copy the robot code
COPY my-rsb-robot/ .

# Set the default command
CMD ["conda", "run", "-n", "robot-env", "python", "-m", "robocorp.tasks", "run", "tasks.py"]
