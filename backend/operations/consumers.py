from channels.generic.websocket import AsyncJsonWebsocketConsumer


class OperationsConsumer(AsyncJsonWebsocketConsumer):
    group = "operations"

    async def connect(self):
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def broadcast(self, event):  # called for messages of type "broadcast"
        await self.send_json(event["payload"])