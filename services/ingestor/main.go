package main

import (
	"bytes"
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/config"
	"github.com/aws/aws-sdk-go-v2/service/s3"
	mqtt "github.com/eclipse/paho.mqtt.golang"
	_ "github.com/lib/pq"
)

type TelemetryPayload struct {
	VehicleID string  `json:"vehicle_id"`
	SocPct    float64 `json:"soc_pct"`
	TempC     float64 `json:"temp_c"`
	VoltageV  float64 `json:"voltage_v"`
	Timestamp string  `json:"timestamp"`
}

func envOr(k, def string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return def
}

func main() {
	mqttBroker := envOr("MQTT_BROKER", "tcp://127.0.0.1:1883")
	mqttTopic := envOr("MQTT_TOPIC", "telemetry/warehouse1/+/metrics")
	pgDSN := envOr("PG_DSN", "postgres://gc_admin:change_me_in_prod@127.0.0.1:5432/battery_telemetry?sslmode=disable")
	s3Bucket := envOr("S3_BUCKET", "gc-battery-telemetry-872138775318-aps1")
	awsRegion := envOr("AWS_REGION", "ap-south-1")

	db, err := sql.Open("postgres", pgDSN)
	if err != nil {
		log.Fatalf("db open error: %v", err)
	}
	defer db.Close()

	cfg, err := config.LoadDefaultConfig(context.Background(), config.WithRegion(awsRegion))
	if err != nil {
		log.Fatalf("aws config error: %v", err)
	}
	s3Client := s3.NewFromConfig(cfg)

	opts := mqtt.NewClientOptions().AddBroker(mqttBroker).SetClientID("gc-go-ingestor")
	opts.OnConnect = func(c mqtt.Client) {
		log.Printf("[GO-MQTT] Connected to %s, subscribing %s", mqttBroker, mqttTopic)
		tok := c.Subscribe(mqttTopic, 1, func(_ mqtt.Client, msg mqtt.Message) {
			var p TelemetryPayload
			if err := json.Unmarshal(msg.Payload(), &p); err != nil {
				log.Printf("[ERR] bad json: %v", err)
				return
			}
			ts := p.Timestamp
			if ts == "" {
				ts = time.Now().UTC().Format(time.RFC3339)
			}
			_, err := db.Exec(
				`INSERT INTO battery_telemetry (vehicle_id, soc_pct, temp_c, voltage_v, recorded_at) VALUES ($1,$2,$3,$4,$5)`,
				p.VehicleID, p.SocPct, p.TempC, p.VoltageV, ts,
			)
			if err != nil {
				log.Printf("[ERR] db insert: %v", err)
				return
			}
			key := fmt.Sprintf("raw/warehouse1/%s/%s.json", p.VehicleID, time.Now().UTC().Format("2006/01/02/150405.000000"))
			_, err = s3Client.PutObject(context.Background(), &s3.PutObjectInput{
				Bucket: aws.String(s3Bucket),
				Key:    aws.String(key),
				Body:   bytes.NewReader(msg.Payload()),
			})
			if err != nil {
				log.Printf("[ERR] s3 put: %v", err)
				return
			}
			log.Printf("[GO-INGESTED] %s soc=%.2f%% -> s3://%s/%s", p.VehicleID, p.SocPct, s3Bucket, key)
		})
		if tok.Wait() && tok.Error() != nil {
			log.Printf("[ERR] subscribe: %v", tok.Error())
		}
	}

	client := mqtt.NewClient(opts)
	if tok := client.Connect(); tok.Wait() && tok.Error() != nil {
		log.Fatalf("mqtt connect error: %v", tok.Error())
	}
	defer client.Disconnect(250)

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM)
	<-sigCh
	log.Println("[GO-MQTT] Shutting down")
}
