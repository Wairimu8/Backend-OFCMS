from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import CaseAccessLog, CaseNote, CaseRisk, WelfareAssessment, FollowUpVisit
import logging

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Extract client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Extract user agent from request"""
    return request.META.get('HTTP_USER_AGENT', 'Unknown')


def log_case_access(user, child, action, resource_type, resource_id, details=None, request=None):
    """Utility function to log case access"""
    try:
        ip_address = get_client_ip(request) if request else 'Unknown'
        user_agent = get_user_agent(request) if request else 'Unknown'
        
        CaseAccessLog.objects.create(
            user=user,
            child=child,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details
        )
        logger.info(f"Access logged: User {user.username} - Action: {action} - Resource: {resource_type}#{resource_id} - Child: {child.id}")
    except Exception as e:
        logger.error(f"Error logging case access: {str(e)}")


@receiver(post_save, sender=CaseNote)
def log_case_note_creation(sender, instance, created, **kwargs):
    """Log when a case note is created or updated"""
    if created:
        action = 'Create Note'
    else:
        action = 'Edit'
    
    try:
        log_case_access(
            user=instance.created_by,
            child=instance.child,
            action=action,
            resource_type='Case Note',
            resource_id=instance.id,
            details=f"Note type: {instance.note_type}"
        )
    except Exception as e:
        logger.error(f"Error logging case note: {str(e)}")


@receiver(post_save, sender=CaseRisk)
def log_case_risk_creation(sender, instance, created, **kwargs):
    """Log when a case risk is flagged or updated"""
    if created:
        action = 'Flag Risk'
    else:
        action = 'Edit'
    
    try:
        log_case_access(
            user=instance.created_by,
            child=instance.child,
            action=action,
            resource_type='Risk Assessment',
            resource_id=instance.id,
            details=f"Risk type: {instance.risk_type}, Level: {instance.risk_level}"
        )
    except Exception as e:
        logger.error(f"Error logging case risk: {str(e)}")


@receiver(post_save, sender=WelfareAssessment)
def log_welfare_assessment_creation(sender, instance, created, **kwargs):
    """Log when a welfare assessment is created or updated"""
    if created:
        action = 'Create Assessment'
    else:
        action = 'Edit'
    
    try:
        child = instance.visit.child if instance.visit else None
        if child:
            log_case_access(
                user=instance.assessor,
                child=child,
                action=action,
                resource_type='Welfare Assessment',
                resource_id=instance.id,
                details=f"Assessment type: {instance.assessment_type}, Status: {instance.recommendation_status}"
            )
    except Exception as e:
        logger.error(f"Error logging welfare assessment: {str(e)}")


@receiver(post_save, sender=FollowUpVisit)
def log_followup_visit_creation(sender, instance, created, **kwargs):
    """Log when a follow-up visit is created or updated"""
    if created:
        action = 'Schedule Visit'
    else:
        action = 'Edit'
    
    try:
        user = instance.scheduled_by if instance.scheduled_by else instance.social_worker
        if user:
            log_case_access(
                user=user,
                child=instance.child,
                action=action,
                resource_type='Follow-up Visit',
                resource_id=instance.id,
                details=f"Status: {instance.status}, Date: {instance.scheduled_date}"
            )
    except Exception as e:
        logger.error(f"Error logging follow-up visit: {str(e)}")


@receiver(post_delete, sender=CaseNote)
def log_case_note_deletion(sender, instance, **kwargs):
    """Log when a case note is deleted"""
    try:
        # Get current user from request if available - for now log with None (to be improved with middleware)
        logger.warning(f"Case Note #{instance.id} deleted - Delete logging requires middleware implementation")
    except Exception as e:
        logger.error(f"Error logging case note deletion: {str(e)}")


@receiver(post_delete, sender=CaseRisk)
def log_case_risk_deletion(sender, instance, **kwargs):
    """Log when a case risk is deleted"""
    try:
        logger.warning(f"Case Risk #{instance.id} deleted - Delete logging requires middleware implementation")
    except Exception as e:
        logger.error(f"Error logging case risk deletion: {str(e)}")


@receiver(post_delete, sender=WelfareAssessment)
def log_welfare_assessment_deletion(sender, instance, **kwargs):
    """Log when a welfare assessment is deleted"""
    try:
        logger.warning(f"Welfare Assessment #{instance.id} deleted - Delete logging requires middleware implementation")
    except Exception as e:
        logger.error(f"Error logging welfare assessment deletion: {str(e)}")


@receiver(post_delete, sender=FollowUpVisit)
def log_followup_visit_deletion(sender, instance, **kwargs):
    """Log when a follow-up visit is deleted"""
    try:
        logger.warning(f"Follow-up Visit #{instance.id} deleted - Delete logging requires middleware implementation")
    except Exception as e:
        logger.error(f"Error logging follow-up visit deletion: {str(e)}")
