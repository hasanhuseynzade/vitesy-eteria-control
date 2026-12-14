import secrets
from aiovitesy.mqtt import (
    _aws_iot_client, _wait_for_shadow_response, _ShadowRequest,
    SHADOW_TIMEOUT, meteorjson,
)

async def set_shadow_state(certificate, device_id, state):
    topic = f"$aws/things/{device_id}/shadow"
    token = secrets.token_hex(8)
    async with _aws_iot_client(certificate) as client:
        await client.subscribe(f"{topic}/update/accepted")
        await client.subscribe(f"{topic}/update/rejected")
        await client.publish(f"{topic}/update", payload=meteorjson.dumps(
            {"state": {"desired": state}, "clientToken": token}))
        await _wait_for_shadow_response(client, _ShadowRequest(
            accepted_topic=f"{topic}/update/accepted",
            rejected_topic=f"{topic}/update/rejected",
            client_token=token, description="Eteria update"),
            timeout=SHADOW_TIMEOUT)
