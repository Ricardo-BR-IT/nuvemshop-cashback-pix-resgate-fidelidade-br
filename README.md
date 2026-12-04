# Nuvemshop Cashback PIX & Resgate Fidelidade BR (NUVEMSHOP)

Automatiza a emissão de cashback em PIX real após a confirmação do webhook de pagamento, calculando margem líquida por SKU e gerando link de resgate via API de notificação.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/nuvemshop/nuvemshop-cashback-pix-resgate-fidelidade-br
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/nuvemshop/nuvemshop-cashback-pix-resgate-fidelidade-br/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/nuvemshop/nuvemshop-cashback-pix-resgate-fidelidade-br`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/nuvemshop-cashback-pix-resgate-fidelidade-br/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
