# 阿里云 ACK 部署指南

## 前提条件

1. 阿里云账号已开通
2. 已创建 ACK 托管集群
3. 已配置 kubectl 和 helm

## 步骤 1: 准备集群

```bash
# 创建 GPU 节点池
# 推荐使用 gn7i 系列 (NVIDIA A10)

# 查看节点
kubectl get nodes
```

## 步骤 2: 部署 Redis

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install redis bitnami/redis \
  --set architecture=standalone \
  --set auth.password=your-password
```

## 步骤 3: 部署 vllm

```bash
kubectl apply -f deploy/k8s/vllm.yaml
```

## 步骤 4: 部署网关

```bash
# 修改镜像地址
# 在 deploy/k8s/gateway.yaml 中修改 image 为你的镜像仓库

# 推送镜像
docker build -t registry.cn-hangzhou.aliyuncs.com/your-namespace/llm-gateway:latest .
docker push registry.cn-hangzhou.aliyuncs.com/your-namespace/llm-gateway:latest

# 部署
kubectl apply -f deploy/k8s/gateway.yaml
```

## 步骤 5: 配置 SLB

```bash
# 获取服务外部 IP
kubectl get svc llm-gateway

# 在阿里云控制台配置 SLB 转发
```

## 步骤 6: 部署监控

```bash
# 部署 Prometheus Operator
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace

# 访问 Grafana
kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring
# 默认账号密码：admin/prom-operator
```

## 成本优化建议

### 1. 使用按量付费 GPU

```yaml
# 创建按量付费节点池
# 在 ACK 控制台选择：
# - 计费方式：按量付费
# - 自动释放时间：24 小时
# - 抢占式实例：可进一步降低成本
```

### 2. 配置 HPA 自动伸缩

```bash
# 已包含在 gateway.yaml 中
# 根据 CPU/内存使用率自动扩缩容
```

### 3. 使用 Spot 实例

```yaml
# 在节点池配置中使用抢占式实例
# 成本可降低 70-90%
```

### 4. 模型量化

```bash
# 使用 INT8/INT4 量化模型减少显存占用
# 单卡可部署更大模型
```

## 监控告警

### 关键指标

| 指标 | 阈值 | 说明 |
|------|------|------|
| GPU 利用率 | >80% | 考虑扩容 |
| 显存使用率 | >90% | 可能 OOM |
| 请求延迟 P99 | >5s | 性能下降 |
| 错误率 | >1% | 服务异常 |

### 配置告警

在 Grafana 中配置告警规则，通过钉钉/短信通知。

## 常见问题

### Q: GPU 驱动问题？

A: ACK 已预装 GPU 驱动，如需更新：
```bash
kubectl apply -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/main/deployments/static/nvidia-device-plugin.yml
```

### Q: 如何查看日志？

```bash
kubectl logs -f deployment/llm-gateway
kubectl logs -f deployment/vllm
```

### Q: 如何测试服务？

```bash
# 获取 SLB 地址
export GATEWAY_URL=$(kubectl get svc llm-gateway -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# 测试
curl http://$GATEWAY_URL/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-test-key" \
  -d '{"model":"qwen-7b","messages":[{"role":"user","content":"Hello"}]}'
```
