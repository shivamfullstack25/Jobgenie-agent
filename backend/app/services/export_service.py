"""
Export Service for JobGenie Backend.

This module provides comprehensive export functionality for generating PDF and CSV
reports of user data including job matches, application logs, analytics, and more
with professional formatting and customization options.
"""

import csv
import io
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from uuid import uuid4

# PDF generation
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.platypus import Image as ReportLabImage
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY

# Excel generation
import xlsxwriter
from xlsxwriter.workbook import Workbook

from app.core.config import get_settings
from app.core.logging import get_logger, log_performance
from app.models.exports import (
    ExportType, ExportFormat, ExportStatus,
    JobMatchExportData, ApplicationLogExportData, ResumeExportData,
    CoverLetterExportData, AnalyticsExportData,
    PDFExportOptions, CSVExportOptions, ExcelExportOptions,
    get_export_filename, get_export_expiry_time
)
from app.utils.retry import retry_async

logger = get_logger("jobgenie.export_service")
settings = get_settings()


class ExportError(Exception):
    """Custom exception for export operations."""
    pass


class ExportService:
    """
    Comprehensive export service for generating various file formats.
    
    Features:
    - PDF generation with professional templates
    - CSV export with customizable formatting
    - Excel reports with charts and styling
    - Secure file storage and cleanup
    - Background processing support
    """
    
    def __init__(self):
        """Initialize export service."""
        self.export_dir = Path(settings.UPLOAD_DIRECTORY if hasattr(settings, 'UPLOAD_DIRECTORY') else 'uploads') / 'exports'
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for different export types
        for export_type in ExportType:
            (self.export_dir / export_type.value).mkdir(exist_ok=True)
    
    @log_performance("generate_export")
    async def generate_export(
        self,
        export_type: ExportType,
        export_format: ExportFormat,
        data: List[Any],
        user_id: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate an export file based on type and format.
        
        Args:
            export_type: Type of data to export
            export_format: Output format (PDF, CSV, Excel)
            data: List of data objects to export
            user_id: ID of the user requesting the export
            options: Export-specific options
            
        Returns:
            Dictionary with file information
        """
        try:
            # Generate filename
            filename = get_export_filename(export_type, export_format, user_id)
            file_path = self.export_dir / export_type.value / filename
            
            # Ensure directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Generate export based on format
            if export_format == ExportFormat.PDF:
                await self._generate_pdf(export_type, data, str(file_path), options)
            elif export_format == ExportFormat.CSV:
                await self._generate_csv(export_type, data, str(file_path), options)
            elif export_format == ExportFormat.EXCEL:
                await self._generate_excel(export_type, data, str(file_path), options)
            else:
                raise ExportError(f"Unsupported export format: {export_format}")
            
            # Get file size
            file_size = file_path.stat().st_size
            
            logger.info(
                f"Export generated successfully: {filename}",
                extra={
                    "export_type": export_type.value,
                    "export_format": export_format.value,
                    "user_id": user_id,
                    "file_size": file_size,
                    "record_count": len(data)
                }
            )
            
            return {
                "filename": filename,
                "file_path": str(file_path),
                "file_size": file_size,
                "record_count": len(data),
                "expires_at": get_export_expiry_time()
            }
            
        except Exception as e:
            logger.error(
                f"Export generation failed: {str(e)}",
                extra={
                    "export_type": export_type.value,
                    "export_format": export_format.value,
                    "user_id": user_id,
                    "error": str(e)
                },
                exc_info=True
            )
            raise ExportError(f"Export generation failed: {str(e)}")
    
    async def _generate_pdf(
        self,
        export_type: ExportType,
        data: List[Any],
        file_path: str,
        options: Optional[Dict[str, Any]] = None
    ):
        """Generate PDF export with professional formatting."""
        try:
            # Parse options
            pdf_options = PDFExportOptions(**(options or {}))
            
            # Set page size and orientation
            page_size = landscape(A4) if pdf_options.page_orientation == "landscape" else A4
            
            # Create PDF document
            doc = SimpleDocTemplate(
                file_path,
                pagesize=page_size,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Build PDF content
            story = []
            styles = getSampleStyleSheet()
            
            # Add cover page if requested
            if pdf_options.include_cover_page:
                story.extend(self._create_pdf_cover_page(export_type, len(data), styles, pdf_options))
                story.append(PageBreak())
            
            # Add summary if requested
            if pdf_options.include_summary:
                story.extend(self._create_pdf_summary(export_type, data, styles, pdf_options))
                story.append(Spacer(1, 20))
            
            # Add main content based on export type
            if export_type == ExportType.JOB_MATCHES:
                story.extend(self._create_job_matches_pdf_content(data, styles, pdf_options))
            elif export_type == ExportType.APPLICATION_LOGS:
                story.extend(self._create_application_logs_pdf_content(data, styles, pdf_options))
            elif export_type == ExportType.RESUMES_DATA:
                story.extend(self._create_resumes_pdf_content(data, styles, pdf_options))
            elif export_type == ExportType.ANALYTICS_REPORT:
                story.extend(self._create_analytics_pdf_content(data, styles, pdf_options))
            
            # Build PDF
            doc.build(story)
            
        except Exception as e:
            logger.error(f"PDF generation failed: {str(e)}")
            raise ExportError(f"PDF generation failed: {str(e)}")
    
    def _create_pdf_cover_page(
        self,
        export_type: ExportType,
        record_count: int,
        styles: Any,
        options: PDFExportOptions
    ) -> List[Any]:
        """Create a professional cover page for PDF exports."""
        story = []
        
        # Title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#1f2937')
        )
        
        # Subtitle style
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#6b7280')
        )
        
        # Add logo if provided
        if options.logo_url:
            try:
                logo = ReportLabImage(options.logo_url, width=2*inch, height=1*inch)
                story.append(logo)
                story.append(Spacer(1, 20))
            except:
                pass  # Skip logo if not accessible
        
        # Add title
        title_map = {
            ExportType.JOB_MATCHES: "Job Matches Report",
            ExportType.APPLICATION_LOGS: "Application History Report",
            ExportType.RESUMES_DATA: "Resume Collection Report",
            ExportType.ANALYTICS_REPORT: "Analytics Report"
        }
        
        title = Paragraph(title_map.get(export_type, "JobGenie Export Report"), title_style)
        story.append(title)
        
        # Add subtitle with record count
        subtitle = Paragraph(f"Generated on {datetime.utcnow().strftime('%B %d, %Y')}<br/>{record_count} records included", subtitle_style)
        story.append(subtitle)
        
        story.append(Spacer(1, 50))
        
        # Add company info if provided
        if options.company_info:
            company_style = ParagraphStyle(
                'CompanyInfo',
                parent=styles['Normal'],
                fontSize=12,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#6b7280')
            )
            
            for key, value in options.company_info.items():
                info = Paragraph(f"<b>{key}:</b> {value}", company_style)
                story.append(info)
                story.append(Spacer(1, 10))
        
        return story
    
    def _create_pdf_summary(
        self,
        export_type: ExportType,
        data: List[Any],
        styles: Any,
        options: PDFExportOptions
    ) -> List[Any]:
        """Create summary section for PDF exports."""
        story = []
        
        # Summary title
        summary_title = ParagraphStyle(
            'SummaryTitle',
            parent=styles['Heading2'],
            fontSize=18,
            spaceAfter=15,
            textColor=colors.HexColor('#1f2937')
        )
        
        story.append(Paragraph("Executive Summary", summary_title))
        
        # Calculate summary statistics based on export type
        if export_type == ExportType.JOB_MATCHES and data:
            summary_stats = self._calculate_job_matches_summary(data)
        elif export_type == ExportType.APPLICATION_LOGS and data:
            summary_stats = self._calculate_application_logs_summary(data)
        else:
            summary_stats = {"Total Records": len(data)}
        
        # Create summary table
        summary_data = [["Metric", "Value"]]
        for key, value in summary_stats.items():
            summary_data.append([key, str(value)])
        
        summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1f2937')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb'))
        ]))
        
        story.append(summary_table)
        
        return story
    
    def _create_job_matches_pdf_content(
        self,
        data: List[JobMatchExportData],
        styles: Any,
        options: PDFExportOptions
    ) -> List[Any]:
        """Create job matches content for PDF."""
        story = []
        
        # Section title
        section_title = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=15,
            textColor=colors.HexColor('#1f2937')
        )
        
        story.append(Paragraph("Job Matches", section_title))
        
        # Create table data
        table_data = [["Job Title", "Company", "Location", "Platform", "Match Score", "Applied"]]
        
        for job in data:
            match_score = f"{job.match_score:.1f}%" if job.match_score else "N/A"
            applied = "Yes" if job.applied else "No"
            
            table_data.append([
                job.job_title[:30] + "..." if len(job.job_title) > 30 else job.job_title,
                job.company[:20] + "..." if len(job.company) > 20 else job.company,
                job.location[:25] + "..." if len(job.location) > 25 else job.location,
                job.platform.title(),
                match_score,
                applied
            ])
        
        # Create table
        table = Table(table_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch, 0.8*inch, 0.8*inch, 0.6*inch])
        table.setStyle(TableStyle([
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            
            # Data styling
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
            
            # Grid and padding
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(table)
        
        return story
    
    def _create_application_logs_pdf_content(
        self,
        data: List[ApplicationLogExportData],
        styles: Any,
        options: PDFExportOptions
    ) -> List[Any]:
        """Create application logs content for PDF."""
        story = []
        
        # Section title
        section_title = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=15,
            textColor=colors.HexColor('#1f2937')
        )
        
        story.append(Paragraph("Application History", section_title))
        
        # Create table data
        table_data = [["Date", "Job Title", "Company", "Platform", "Status"]]
        
        for app in data:
            status_color = self._get_status_color(app.status)
            
            table_data.append([
                app.applied_at.strftime("%Y-%m-%d"),
                app.job_title[:35] + "..." if len(app.job_title) > 35 else app.job_title,
                app.company[:25] + "..." if len(app.company) > 25 else app.company,
                app.platform.title(),
                app.status.title()
            ])
        
        # Create table
        table = Table(table_data, colWidths=[1*inch, 2.5*inch, 1.5*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10b981')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            
            # Data styling
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0fdf4')]),
            
            # Grid and padding
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(table)
        
        return story
    
    async def _generate_csv(
        self,
        export_type: ExportType,
        data: List[Any],
        file_path: str,
        options: Optional[Dict[str, Any]] = None
    ):
        """Generate CSV export with customizable formatting."""
        try:
            # Parse options
            csv_options = CSVExportOptions(**(options or {}))
            
            with open(file_path, 'w', newline='', encoding=csv_options.encoding) as csvfile:
                # Configure CSV writer
                quote_style_map = {
                    "minimal": csv.QUOTE_MINIMAL,
                    "all": csv.QUOTE_ALL,
                    "non_numeric": csv.QUOTE_NONNUMERIC
                }
                
                writer = csv.writer(
                    csvfile,
                    delimiter=csv_options.delimiter,
                    quoting=quote_style_map.get(csv_options.quote_style, csv.QUOTE_MINIMAL)
                )
                
                # Write data based on export type
                if export_type == ExportType.JOB_MATCHES:
                    self._write_job_matches_csv(writer, data, csv_options)
                elif export_type == ExportType.APPLICATION_LOGS:
                    self._write_application_logs_csv(writer, data, csv_options)
                elif export_type == ExportType.RESUMES_DATA:
                    self._write_resumes_csv(writer, data, csv_options)
                
        except Exception as e:
            logger.error(f"CSV generation failed: {str(e)}")
            raise ExportError(f"CSV generation failed: {str(e)}")
    
    def _write_job_matches_csv(
        self,
        writer: csv.writer,
        data: List[JobMatchExportData],
        options: CSVExportOptions
    ):
        """Write job matches data to CSV."""
        # Write headers
        if options.include_headers:
            headers = [
                "Job Title", "Company", "Location", "Platform", "Match Score (%)",
                "Job URL", "Description", "Requirements", "Salary Range",
                "Job Type", "Remote", "Posted Date", "Applied", 
                "Application Date", "Application Status", "Scraped At"
            ]
            writer.writerow(headers)
        
        # Write data rows
        for job in data:
            row = [
                job.job_title,
                job.company,
                job.location,
                job.platform,
                job.match_score if job.match_score is not None else "",
                job.job_url,
                job.description or "",
                "; ".join(job.requirements) if job.requirements else "",
                job.salary_range or "",
                job.job_type or "",
                "Yes" if job.remote else "No",
                job.posted_date or "",
                "Yes" if job.applied else "No",
                job.application_date.strftime(options.date_format) if job.application_date else "",
                job.application_status or "",
                job.scraped_at.strftime(options.date_format)
            ]
            writer.writerow(row)
    
    def _write_application_logs_csv(
        self,
        writer: csv.writer,
        data: List[ApplicationLogExportData],
        options: CSVExportOptions
    ):
        """Write application logs data to CSV."""
        # Write headers
        if options.include_headers:
            headers = [
                "Application Date", "Job Title", "Company", "Platform",
                "Status", "Job URL", "Application ID", "Cover Letter Used",
                "Resume Used", "Response Time (s)", "Session ID", "Error Message"
            ]
            writer.writerow(headers)
        
        # Write data rows
        for app in data:
            row = [
                app.applied_at.strftime(options.date_format),
                app.job_title,
                app.company,
                app.platform,
                app.status,
                app.job_url,
                app.application_id or "",
                "Yes" if app.cover_letter_used else "No",
                app.resume_used or "",
                app.response_time_seconds or "",
                app.session_id or "",
                app.error_message or ""
            ]
            writer.writerow(row)
    
    async def _generate_excel(
        self,
        export_type: ExportType,
        data: List[Any],
        file_path: str,
        options: Optional[Dict[str, Any]] = None
    ):
        """Generate Excel export with charts and formatting."""
        try:
            # Parse options
            excel_options = ExcelExportOptions(**(options or {}))
            
            workbook = xlsxwriter.Workbook(file_path)
            
            # Create formats
            header_format = workbook.add_format({
                'bold': True,
                'bg_color': '#3b82f6',
                'font_color': 'white',
                'border': 1
            })
            
            data_format = workbook.add_format({
                'border': 1,
                'text_wrap': True
            })
            
            # Generate worksheets based on export type
            if export_type == ExportType.JOB_MATCHES:
                self._create_job_matches_excel_sheet(workbook, data, header_format, data_format, excel_options)
            elif export_type == ExportType.APPLICATION_LOGS:
                self._create_application_logs_excel_sheet(workbook, data, header_format, data_format, excel_options)
            
            workbook.close()
            
        except Exception as e:
            logger.error(f"Excel generation failed: {str(e)}")
            raise ExportError(f"Excel generation failed: {str(e)}")
    
    def _create_job_matches_excel_sheet(
        self,
        workbook: Workbook,
        data: List[JobMatchExportData],
        header_format: Any,
        data_format: Any,
        options: ExcelExportOptions
    ):
        """Create job matches Excel worksheet."""
        worksheet = workbook.add_worksheet(options.sheet_names.get('job_matches', 'Job Matches'))
        
        # Write headers
        headers = [
            "Job Title", "Company", "Location", "Platform", "Match Score (%)",
            "Applied", "Salary Range", "Job Type", "Remote", "Posted Date"
        ]
        
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        # Write data
        for row, job in enumerate(data, 1):
            worksheet.write(row, 0, job.job_title, data_format)
            worksheet.write(row, 1, job.company, data_format)
            worksheet.write(row, 2, job.location, data_format)
            worksheet.write(row, 3, job.platform, data_format)
            worksheet.write(row, 4, job.match_score or 0, data_format)
            worksheet.write(row, 5, "Yes" if job.applied else "No", data_format)
            worksheet.write(row, 6, job.salary_range or "", data_format)
            worksheet.write(row, 7, job.job_type or "", data_format)
            worksheet.write(row, 8, "Yes" if job.remote else "No", data_format)
            worksheet.write(row, 9, job.posted_date or "", data_format)
        
        # Auto-adjust column widths
        worksheet.set_column(0, 0, 30)  # Job Title
        worksheet.set_column(1, 1, 20)  # Company
        worksheet.set_column(2, 2, 15)  # Location
        
        # Add auto filter if requested
        if options.auto_filter:
            worksheet.autofilter(0, 0, len(data), len(headers) - 1)
        
        # Freeze headers if requested
        if options.freeze_headers:
            worksheet.freeze_panes(1, 0)
    
    def _calculate_job_matches_summary(self, data: List[JobMatchExportData]) -> Dict[str, Any]:
        """Calculate summary statistics for job matches."""
        total_jobs = len(data)
        applied_jobs = sum(1 for job in data if job.applied)
        avg_match_score = sum(job.match_score or 0 for job in data) / total_jobs if total_jobs > 0 else 0
        
        platforms = {}
        for job in data:
            platforms[job.platform] = platforms.get(job.platform, 0) + 1
        
        return {
            "Total Jobs": total_jobs,
            "Applied Jobs": applied_jobs,
            "Application Rate": f"{(applied_jobs/total_jobs*100):.1f}%" if total_jobs > 0 else "0%",
            "Average Match Score": f"{avg_match_score:.1f}%",
            "Top Platform": max(platforms.items(), key=lambda x: x[1])[0] if platforms else "N/A",
            "Remote Jobs": sum(1 for job in data if job.remote),
            "Date Range": f"{min(job.scraped_at for job in data).strftime('%Y-%m-%d')} to {max(job.scraped_at for job in data).strftime('%Y-%m-%d')}" if data else "N/A"
        }
    
    def _calculate_application_logs_summary(self, data: List[ApplicationLogExportData]) -> Dict[str, Any]:
        """Calculate summary statistics for application logs."""
        total_apps = len(data)
        successful_apps = sum(1 for app in data if app.status.lower() in ['applied', 'successful', 'completed'])
        
        platforms = {}
        for app in data:
            platforms[app.platform] = platforms.get(app.platform, 0) + 1
        
        return {
            "Total Applications": total_apps,
            "Successful Applications": successful_apps,
            "Success Rate": f"{(successful_apps/total_apps*100):.1f}%" if total_apps > 0 else "0%",
            "Cover Letters Used": sum(1 for app in data if app.cover_letter_used),
            "Top Platform": max(platforms.items(), key=lambda x: x[1])[0] if platforms else "N/A",
            "Date Range": f"{min(app.applied_at for app in data).strftime('%Y-%m-%d')} to {max(app.applied_at for app in data).strftime('%Y-%m-%d')}" if data else "N/A",
            "Average Response Time": f"{sum(app.response_time_seconds or 0 for app in data) / total_apps:.1f}s" if total_apps > 0 else "N/A"
        }
    
    def _get_status_color(self, status: str) -> str:
        """Get color for application status."""
        status_colors = {
            "applied": "#10b981",
            "successful": "#10b981", 
            "completed": "#10b981",
            "failed": "#ef4444",
            "error": "#ef4444",
            "pending": "#f59e0b",
            "skipped": "#6b7280"
        }
        return status_colors.get(status.lower(), "#6b7280")
    
    async def cleanup_expired_exports(self):
        """Clean up expired export files."""
        try:
            current_time = datetime.utcnow()
            cleaned_count = 0
            
            for export_type_dir in self.export_dir.iterdir():
                if export_type_dir.is_dir():
                    for file_path in export_type_dir.iterdir():
                        if file_path.is_file():
                            # Check if file is older than 7 days
                            file_age = current_time - datetime.fromtimestamp(file_path.stat().st_mtime)
                            if file_age > timedelta(days=7):
                                file_path.unlink()
                                cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} expired export files")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired exports: {e}")
            return 0
    
    def get_file_download_url(self, file_path: str, expires_in_hours: int = 24) -> str:
        """Generate a temporary download URL for an export file."""
        # In production, this would generate a signed URL or token
        # For now, return a simple path that the API can serve
        filename = Path(file_path).name
        return f"/api/v1/exports/download/{filename}"


# Global export service instance
export_service = ExportService()

# Export main service
__all__ = ["ExportService", "export_service", "ExportError"] 