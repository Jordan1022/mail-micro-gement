from app.adapters.base import ProviderCapabilities


class GmailAdapter:
    provider_name = "gmail"
    adapter_version = "0.1.0"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_batch_delete=True,
            supports_undo=False,
            supports_watch_api=True,
            max_batch_size=1000,
        )
