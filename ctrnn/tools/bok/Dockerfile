# Runs Broccoli's released compiler (Loom/Bok v0.16.1, lm-linux.deb) in an Ubuntu 24.04 container, because the
# binary needs glibc 2.38 and this host has 2.35. Nothing is installed on the host.
#   docker build -t ctrnn-bok:0.16.1 -f ctrnn/tools/bok/Dockerfile ctrnn/build/bok/dl
#   docker run --rm --network none -u $(id -u):$(id -g) -v <project dir>:/work ctrnn-bok:0.16.1 build
FROM ubuntu:noble-20251013
COPY lm-linux.deb /tmp/lm-linux.deb
RUN apt-get update \
 && apt-get install -y --no-install-recommends /tmp/lm-linux.deb \
 && rm -rf /var/lib/apt/lists/* /tmp/lm-linux.deb
WORKDIR /work
ENTRYPOINT ["lm"]
