FROM rust:1-bookworm@sha256:2c873f08f668851095c2df73442a1a3097ba696d5a3ad46b05b52b69cf6b2e19 AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src/ ./src/
RUN cargo build --release --locked

FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN install -d -m 0700 -o 10001 -g 10001 /data
COPY --from=build /src/target/release/idemify-cps-example /usr/local/bin/
USER 10001:10001
ENV CPS_BIND=0.0.0.0:8080 CPS_DB=/data/cps.db
VOLUME ["/data"]
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/idemify-cps-example"]
