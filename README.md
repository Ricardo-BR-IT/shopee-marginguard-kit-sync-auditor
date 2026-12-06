# Shopee MarginGuard & Kit-Sync Auditor (SHOPEE)

Automates real-time net margin calculation by subtracting 20% total commission + fixed fees from gross revenue, while preventing overselling via automatic kit-component stock deduction across linked Shopee listings.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopee-marginguard-kit-sync-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopee-marginguard-kit-sync-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopee-marginguard-kit-sync-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopee-marginguard-kit-sync-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
