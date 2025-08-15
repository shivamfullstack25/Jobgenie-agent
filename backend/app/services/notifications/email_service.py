import asyncio
from datetime import datetime
from typing import Optional

from jinja2 import Template
from loguru import logger
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import get_settings

settings = get_settings()


async def send_application_notification(
    to_email: str, 
    job_url: str,
    job_title: str = "Job Application",
    company_name: str = "Company"
) -> Optional[int]:
    """
    Send email notification about job application.
    
    Args:
        to_email: Recipient email address
        job_url: URL of the job applied to
        job_title: Title of the job position
        company_name: Name of the company
        
    Returns:
        Status code if successful, None if failed
    """
    if not settings.SENDGRID_API_KEY:
        logger.warning("SendGrid API key not configured. Email notification skipped.")
        return None
    
    try:
        # Create email content
        subject = f"✅ JobGenie: Applied to {job_title}"
        
        html_template = """
        <html>
        <body style="font-family: Arial, sans-serif; margin: 20px; color: #333;">
            <div style="max-width: 600px; margin: 0 auto;">
                <h2 style="color: #2E86AB;">🚀 Job Application Submitted!</h2>
                
                <p>Great news! Your application has been successfully submitted through JobGenie.</p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <strong>Job Details:</strong><br>
                    <strong>Position:</strong> {{ job_title }}<br>
                    <strong>Company:</strong> {{ company_name }}<br>
                    <strong>Applied:</strong> {{ applied_date }}<br>
                    <strong>Job URL:</strong> <a href="{{ job_url }}" style="color: #2E86AB;">View Job Posting</a>
                </div>
                
                <p>Your application is now in the hands of the hiring team. We'll continue monitoring for updates and opportunities that match your profile.</p>
                
                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    <p>This email was sent by JobGenie Auto-Apply Agent.<br>
                    If you have any questions, please contact support.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_content = template.render(
            job_title=job_title,
            company_name=company_name,
            job_url=job_url,
            applied_date=datetime.now().strftime("%Y-%m-%d %H:%M")
        )
        
        # Create and send email
        message = Mail(
            from_email=settings.NOTIFICATION_FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            html_content=html_content
        )
        
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        
        logger.info(f"Application notification sent to {to_email} for job: {job_url}")
        return response.status_code
        
    except Exception as e:
        logger.error(f"Failed to send email notification: {str(e)}")
        return None


async def send_daily_summary_email(
    to_email: str,
    applications_today: list,
    total_applications: int
) -> Optional[int]:
    """
    Send daily summary of job applications.
    
    Args:
        to_email: Recipient email address
        applications_today: List of jobs applied to today
        total_applications: Total number of applications this week/month
        
    Returns:
        Status code if successful, None if failed
    """
    if not settings.SENDGRID_API_KEY:
        logger.warning("SendGrid API key not configured. Email notification skipped.")
        return None
    
    try:
        subject = f"📊 JobGenie Daily Summary - {len(applications_today)} Applications Today"
        
        html_template = """
        <html>
        <body style="font-family: Arial, sans-serif; margin: 20px; color: #333;">
            <div style="max-width: 600px; margin: 0 auto;">
                <h2 style="color: #2E86AB;">📊 Your JobGenie Daily Summary</h2>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <h3 style="margin-top: 0;">Today's Activity</h3>
                    <p><strong>{{ applications_count }}</strong> job applications submitted</p>
                    <p><strong>{{ total_applications }}</strong> total applications this period</p>
                </div>
                
                {% if applications_today %}
                <h3>Jobs Applied Today:</h3>
                <ul>
                    {% for app in applications_today %}
                    <li style="margin-bottom: 10px;">
                        <strong>{{ app.job_title }}</strong> at {{ app.company_name }}<br>
                        <small><a href="{{ app.job_url }}" style="color: #2E86AB;">View Job</a></small>
                    </li>
                    {% endfor %}
                </ul>
                {% else %}
                <p>No applications submitted today.</p>
                {% endif %}
                
                <div style="margin-top: 30px; padding: 15px; background-color: #e7f3ff; border-radius: 5px;">
                    <p style="margin: 0;"><strong>💡 Tip:</strong> Keep refining your resume and cover letter based on the feedback from applications!</p>
                </div>
                
                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    <p>This email was sent by JobGenie.<br>
                    You can manage your notification preferences in your account settings.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_content = template.render(
            applications_count=len(applications_today),
            applications_today=applications_today,
            total_applications=total_applications
        )
        
        message = Mail(
            from_email=settings.NOTIFICATION_FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            html_content=html_content
        )
        
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        
        logger.info(f"Daily summary email sent to {to_email}")
        return response.status_code
        
    except Exception as e:
        logger.error(f"Failed to send daily summary email: {str(e)}")
        return None


async def send_error_notification(
    to_email: str,
    error_message: str,
    job_url: str = None
) -> Optional[int]:
    """
    Send notification about application errors.
    
    Args:
        to_email: Recipient email address
        error_message: Description of the error
        job_url: URL of the job that failed (if applicable)
        
    Returns:
        Status code if successful, None if failed
    """
    if not settings.SENDGRID_API_KEY:
        logger.warning("SendGrid API key not configured. Email notification skipped.")
        return None
    
    try:
        subject = "⚠️ JobGenie: Application Error"
        
        html_template = """
        <html>
        <body style="font-family: Arial, sans-serif; margin: 20px; color: #333;">
            <div style="max-width: 600px; margin: 0 auto;">
                <h2 style="color: #dc3545;">⚠️ Application Error</h2>
                
                <p>We encountered an issue while processing your job application:</p>
                
                <div style="background-color: #f8d7da; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #dc3545;">
                    <strong>Error:</strong> {{ error_message }}
                    {% if job_url %}
                    <br><strong>Job URL:</strong> <a href="{{ job_url }}">{{ job_url }}</a>
                    {% endif %}
                </div>
                
                <p>Please try applying manually or contact support if this issue persists.</p>
                
                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    <p>This email was sent by JobGenie Auto-Apply Agent.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        template = Template(html_template)
        html_content = template.render(
            error_message=error_message,
            job_url=job_url
        )
        
        message = Mail(
            from_email=settings.NOTIFICATION_FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            html_content=html_content
        )
        
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        
        logger.info(f"Error notification sent to {to_email}")
        return response.status_code
        
    except Exception as e:
        logger.error(f"Failed to send error notification: {str(e)}")
        return None


# Mock email service for testing when SendGrid is not configured
async def send_mock_email(to_email: str, subject: str, content: str) -> int:
    """
    Mock email service for testing purposes.
    """
    logger.info(f"MOCK EMAIL - To: {to_email}, Subject: {subject}")
    logger.debug(f"MOCK EMAIL - Content: {content}")
    await asyncio.sleep(0.1)  # Simulate email sending delay
    return 200 