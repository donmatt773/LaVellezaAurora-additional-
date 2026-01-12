from channels.generic.websocket import AsyncWebsocketConsumer
import json
import logging

logger = logging.getLogger(__name__)

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        logger.info(f"WebSocket connection attempt from {self.scope.get('client', 'unknown')}")
        # Check if Redis is available
        if self.channel_layer is not None:
            try:
                await self.channel_layer.group_add('notifications', self.channel_name)
                await self.channel_layer.group_add('rooms_updates', self.channel_name)
                logger.info(f"WebSocket connected and added to notifications and rooms_updates groups: {self.channel_name}")
            except Exception as e:
                logger.error(f"Channel layer unavailable (Redis not running): {e}")
                self.channel_layer = None  # Disable channel layer for this connection
        else:
            logger.warning("WebSocket connected but channel layer is None (no Redis)")
        await self.accept()
        logger.info("WebSocket connection accepted")

    async def disconnect(self, close_code):
        logger.info(f"WebSocket disconnecting with code: {close_code}")
        if self.channel_layer is not None:
            try:
                await self.channel_layer.group_discard('notifications', self.channel_name)
                await self.channel_layer.group_discard('rooms_updates', self.channel_name)
                logger.info(f"WebSocket removed from notifications and rooms_updates groups: {self.channel_name}")
            except Exception as e:
                logger.error(f"WebSocket disconnect failed: {e}")

    async def receive(self, text_data):
        pass

    async def send_notification(self, event):
        try:
            logger.info(f"Sending notification to WebSocket: {event['message']}")
            await self.send(text_data=json.dumps(event['message']))
            logger.info("Notification sent successfully")
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    async def special_offer_update(self, event):
        """Handle special offer updates"""
        try:
            logger.info(f"Sending special offer update to WebSocket: {event['message']}")
            await self.send(text_data=json.dumps(event['message']))
            logger.info("Special offer update sent successfully")
        except Exception as e:
            logger.error(f"Failed to send special offer update: {e}")