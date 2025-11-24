# YOLOv10 Enterprise Deployment Guide

## Overview

This guide covers deploying YOLOv10 in production enterprise environments with high availability, security, and observability.

## Architecture

```
┌─────────────────┐
│   Load Balancer │
│   (NGINX/ALB)   │
└────────┬────────┘
         │
    ┌────┴─────┬──────────┐
    │          │          │
┌───▼───┐  ┌──▼───┐  ┌──▼───┐
│ API 1 │  │ API 2│  │ API 3│
│ Pod   │  │ Pod  │  │ Pod  │
└───┬───┘  └──┬───┘  └──┬───┘
    │         │         │
    └─────────┴─────────┘
              │
    ┌─────────┴─────────┐
    │                   │
┌───▼────────┐  ┌──────▼─────┐
│ Prometheus │  │  Jaeger    │
│  Metrics   │  │  Tracing   │
└────────────┘  └────────────┘
```

## Prerequisites

- Kubernetes 1.20+
- Docker 20.10+
- Helm 3.0+
- GPU nodes (optional but recommended)

## Quick Start

### 1. Build Docker Image

```bash
docker build -f Dockerfile.enterprise -t yolov10-enterprise:latest .
```

### 2. Run Locally

```bash
docker run -p 8000:8000 -p 9090:9090 \
  -e ENVIRONMENT=production \
  -e SECRET_KEY=your-secret-key \
  yolov10-enterprise:latest
```

### 3. Deploy to Kubernetes

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `ENVIRONMENT` | Environment (development/staging/production) | development | No |
| `SECRET_KEY` | Secret key for JWT tokens | - | Yes (production) |
| `API_PORT` | API server port | 8000 | No |
| `MODEL_PATH` | Path to model weights | yolov10n.pt | No |
| `ENABLE_AUTH` | Enable API authentication | true | No |
| `LOG_LEVEL` | Logging level | INFO | No |
| `OTLP_ENDPOINT` | OpenTelemetry collector endpoint | None | No |
| `DATABASE_URL` | Database connection string | sqlite:/// | No |

### Secrets Management

**Azure Key Vault:**
```bash
export KEY_VAULT_URL=https://your-vault.vault.azure.net/
```

**AWS Secrets Manager:**
```python
import boto3
secrets = boto3.client('secretsmanager')
secret = secrets.get_secret_value(SecretId='yolov10/api-key')
```

## Security

### API Authentication

All API requests require an API key in the header:

```bash
curl -H "X-API-Key: your-api-key" \
  -X POST https://api.example.com/api/v1/detect \
  -d '{"image_base64": "..."}'
```

### TLS/SSL

Configure TLS in Kubernetes Ingress:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: yolov10-ingress
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
  - hosts:
    - api.example.com
    secretName: yolov10-tls
```

## Monitoring

### Prometheus Metrics

Metrics are exposed at `http://localhost:9090/metrics`:

- `yolo_inferences_total` - Total inferences
- `yolo_inference_duration_seconds` - Inference latency
- `yolo_gpu_memory_bytes` - GPU memory usage
- `yolo_api_requests_total` - API requests

### Grafana Dashboards

Import the pre-built dashboard:
```bash
kubectl apply -f k8s/grafana-dashboard.yaml
```

### Distributed Tracing

View traces in Jaeger:
```bash
kubectl port-forward svc/jaeger 16686:16686
# Open http://localhost:16686
```

## Scaling

### Horizontal Pod Autoscaling

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: yolov10-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: yolov10
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: yolo_inference_duration_seconds
      target:
        type: AverageValue
        averageValue: "500m"
```

### GPU Node Pools

Configure GPU nodes:
```bash
gcloud container node-pools create gpu-pool \
  --accelerator type=nvidia-tesla-t4,count=1 \
  --machine-type n1-standard-4 \
  --num-nodes 3
```

## Disaster Recovery

### Backup Strategy

1. **Model Weights**: Store in S3/Azure Blob
2. **Configuration**: GitOps with Flux/ArgoCD
3. **Database**: Automated daily backups

### Health Checks

- **Liveness**: `GET /health`
- **Readiness**: `GET /ready`

## Performance Optimization

### Model Optimization

```python
# Export to TensorRT for faster inference
from ultralytics import YOLOv10
model = YOLOv10("yolov10n.pt")
model.export(format="engine")  # TensorRT
```

### Caching

Enable Redis caching:
```bash
export CACHE_BACKEND=redis
export REDIS_URL=redis://redis:6379/0
```

## Troubleshooting

### Common Issues

**High Latency:**
- Check GPU availability: `kubectl describe node`
- Review metrics: Prometheus dashboard
- Enable caching

**Out of Memory:**
- Reduce batch size: `MODEL_BATCH_SIZE=8`
- Use smaller model: `yolov10n.pt` instead of `yolov10x.pt`

**Authentication Errors:**
- Verify API key in headers
- Check secrets in Key Vault

## Support

- Documentation: https://docs.ultralytics.com
- Issues: https://github.com/ultralytics/ultralytics/issues
- Enterprise Support: enterprise@ultralytics.com
