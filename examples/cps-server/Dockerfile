FROM rust:1-bookworm AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src/ ./src/
RUN cargo build --release --locked

FROM debian:bookworm-slim
RUN install -d -m 0700 -o 10001 -g 10001 /data
COPY --from=build /src/target/release/idemify-cps-example /usr/local/bin/
USER 10001:10001
ENV CPS_BIND=0.0.0.0:8080 CPS_DB=/data/cps.db
VOLUME ["/data"]
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/idemify-cps-example"]
