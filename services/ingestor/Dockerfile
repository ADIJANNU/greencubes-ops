FROM golang:1.22-alpine AS build
WORKDIR /app
COPY go.mod go.sum* main.go ./
RUN go mod tidy && CGO_ENABLED=0 GOOS=linux go build -o /ingestor main.go

FROM alpine:3.20
RUN adduser -D -u 10001 appuser
USER 10001
COPY --from=build /ingestor /ingestor
ENTRYPOINT ["/ingestor"]
