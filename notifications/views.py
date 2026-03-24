from rest_framework import viewsets, permissions
from .models import Notification
from rest_framework import serializers


class NotificationSerializer(serializers.ModelSerializer):
    # include a computed title for easier display in the UI
    title = serializers.SerializerMethodField()
    # explicitly define recipient as PrimaryKeyRelatedField to properly serialize the FK
    recipient = serializers.PrimaryKeyRelatedField(read_only=True)

    def get_title(self, obj):
        # use first sentence or truncate message
        text = obj.message or ''
        # split on period followed by space, fallback to full text
        title = text.split('. ')[0]
        return title if len(title) <= 60 else title[:57] + '...'

    class Meta:
        model = Notification
        # list fields explicitly so title is included
        fields = ['id', 'recipient', 'message', 'title', 'read', 'created_at', 'sent_at']


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Notification.objects.all()

    def get_queryset(self):
        # Users only see their own notifications
        return Notification.objects.filter(recipient=self.request.user).order_by('-created_at')
