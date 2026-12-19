"""Minimal, configuration-free liveness response."""


def health_payload() -> dict[str, str]:
    return {'status': 'ok'}
