/**
 * Export Logs Page for JobGenie Frontend.
 * 
 * Comprehensive interface for exporting user data in various formats
 * with advanced filtering, templates, progress tracking, and modern UI.
 */

import React, { useState, useEffect, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Download, 
  FileText, 
  Table, 
  BarChart3, 
  Clock, 
  CheckCircle2, 
  XCircle, 
  AlertCircle,
  Settings,
  Filter,
  Calendar,
  File,
  FileSpreadsheet,
  Users,
  Loader2,
  Eye,
  Trash2,
  Plus,
  Search,
  RefreshCw
} from "lucide-react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Calendar as CalendarComponent } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  ExportType,
  ExportFormat,
  ExportStatus,
  ExportRequestCreate,
  ExportRequestResponse,
  ExportStatusResponse,
  ExportListResponse,
  JobMatchesFilter,
  ApplicationLogsFilter,
  PDFExportOptions,
  CSVExportOptions,
  createExportRequest,
  getUserExports,
  getExportStatus,
  downloadExport,
  deleteExport,
  exportJobMatchesCSV,
  exportApplicationLogsPDF,
  pollExportStatus,
  formatFileSize,
  getExportTypeDisplayName,
  getExportStatusColor,
  validateExportRequest
} from "@/api/exportApi";

interface CreateExportForm {
  exportType: ExportType;
  exportFormat: ExportFormat;
  filters: {
    dateFrom?: string;
    dateTo?: string;
    platforms?: string[];
    minScore?: number;
    maxScore?: number;
    statuses?: string[];
    companies?: string[];
    appliedOnly?: boolean;
    remoteOnly?: boolean;
  };
  options: {
    template?: string;
    pageOrientation?: string;
    includeCoverPage?: boolean;
    includeSummary?: boolean;
    includeCharts?: boolean;
    colorScheme?: string;
    delimiter?: string;
    includeHeaders?: boolean;
    dateFormat?: string;
  };
}

export const ExportLogs: React.FC = () => {
  // State management
  const [activeTab, setActiveTab] = useState<"create" | "history">("create");
  const [exports, setExports] = useState<ExportStatusResponse[]>([]);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [exportingQuick, setExportingQuick] = useState<string | null>(null);
  
  // Form state
  const [form, setForm] = useState<CreateExportForm>({
    exportType: ExportType.JOB_MATCHES,
    exportFormat: ExportFormat.CSV,
    filters: {},
    options: {
      template: "professional",
      pageOrientation: "portrait",
      includeCoverPage: true,
      includeSummary: true,
      includeCharts: true,
      colorScheme: "blue",
      delimiter: ",",
      includeHeaders: true,
      dateFormat: "YYYY-MM-DD"
    }
  });
  
  // Statistics
  const [stats, setStats] = useState({
    totalExports: 0,
    activeExports: 0,
    completedExports: 0,
    failedExports: 0
  });

  // Fetch exports on component mount
  useEffect(() => {
    fetchExports();
  }, []);

  // Fetch user exports
  const fetchExports = useCallback(async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      else setRefreshing(true);
      
      const response = await getUserExports();
      setExports(response.exports);
      setStats({
        totalExports: response.total_count,
        activeExports: response.active_exports,
        completedExports: response.completed_exports,
        failedExports: response.failed_exports
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to fetch exports",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Handle quick export
  const handleQuickExport = async (type: "csv" | "pdf") => {
    try {
      setExportingQuick(type);
      
      if (type === "csv") {
        await exportJobMatchesCSV();
        toast({
          title: "Success",
          description: "Job Matches CSV download started!",
        });
      } else {
        await exportApplicationLogsPDF();
        toast({
          title: "Success", 
          description: "Application Logs PDF download started!",
        });
      }
      
    } catch (error: any) {
      toast({
        title: "Export failed",
        description: error.message || "Failed to export data",
        variant: "destructive"
      });
    } finally {
      setExportingQuick(null);
    }
  };

  // Handle advanced export creation
  const handleCreateExport = async () => {
    try {
      // Validate form
      const request: ExportRequestCreate = {
        export_type: form.exportType,
        export_format: form.exportFormat,
        filters: form.filters,
        options: form.options
      };
      
      const validation = validateExportRequest(request);
      if (!validation.valid) {
        toast({
          title: "Validation Error",
          description: validation.errors.join(", "),
          variant: "destructive"
        });
        return;
      }
      
      // Create export request
      const response = await createExportRequest(request);
      
      toast({
        title: "Export Request Created",
        description: `Your ${getExportTypeDisplayName(form.exportType)} export has been queued for processing.`,
      });
      
      setShowCreateDialog(false);
      
      // Start polling for status
      pollExportProgress(response.id);
      
      // Refresh exports list
      await fetchExports(false);
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to create export request",
        variant: "destructive"
      });
    }
  };

  // Poll export progress
  const pollExportProgress = async (exportId: string) => {
    try {
      await pollExportStatus(
        exportId,
        (status) => {
          // Update the specific export in the list
          setExports(prev => 
            prev.map(exp => exp.id === exportId ? status : exp)
          );
        },
        300, // 5 minutes max
        3    // Poll every 3 seconds
      );
      
      toast({
        title: "Export Ready",
        description: "Your export is ready for download!",
      });
      
    } catch (error: any) {
      toast({
        title: "Export Failed",
        description: error.message || "Export processing failed",
        variant: "destructive"
      });
    }
  };

  // Handle download
  const handleDownload = async (exportId: string, filename?: string) => {
    try {
      await downloadExport(exportId, filename);
      toast({
        title: "Download Started",
        description: "Your export file is being downloaded.",
      });
      
      // Refresh to update download timestamp
      await fetchExports(false);
      
    } catch (error: any) {
      toast({
        title: "Download Failed",
        description: error.message || "Failed to download export",
        variant: "destructive"
      });
    }
  };

  // Handle delete
  const handleDelete = async (exportId: string) => {
    try {
      await deleteExport(exportId);
      toast({
        title: "Export Deleted",
        description: "Export has been successfully deleted.",
      });
      
      await fetchExports(false);
      
    } catch (error: any) {
      toast({
        title: "Delete Failed",
        description: error.message || "Failed to delete export",
        variant: "destructive"
      });
    }
  };

  // Get export format icon
  const getExportFormatIcon = (format: ExportFormat) => {
    switch (format) {
      case ExportFormat.PDF:
        return <FileText className="h-4 w-4 text-red-500" />;
      case ExportFormat.CSV:
        return <Table className="h-4 w-4 text-green-500" />;
      case ExportFormat.EXCEL:
        return <FileSpreadsheet className="h-4 w-4 text-blue-500" />;
      default:
        return <File className="h-4 w-4 text-gray-500" />;
    }
  };

  // Get status badge
  const getStatusBadge = (status: ExportStatus) => {
    const statusConfig = {
      [ExportStatus.PENDING]: { 
        label: "Pending", 
        color: "bg-yellow-100 text-yellow-800 border-yellow-200",
        icon: Clock 
      },
      [ExportStatus.PROCESSING]: { 
        label: "Processing", 
        color: "bg-blue-100 text-blue-800 border-blue-200",
        icon: Loader2 
      },
      [ExportStatus.COMPLETED]: { 
        label: "Completed", 
        color: "bg-green-100 text-green-800 border-green-200",
        icon: CheckCircle2 
      },
      [ExportStatus.FAILED]: { 
        label: "Failed", 
        color: "bg-red-100 text-red-800 border-red-200",
        icon: XCircle 
      },
      [ExportStatus.EXPIRED]: { 
        label: "Expired", 
        color: "bg-gray-100 text-gray-800 border-gray-200",
        icon: AlertCircle 
      },
    };
    
    const config = statusConfig[status];
    const Icon = config.icon;
    
    return (
      <Badge variant="outline" className={config.color}>
        <Icon className="h-3 w-3 mr-1" />
        {config.label}
      </Badge>
    );
  };

  if (loading) {
    return (
      <PageWrapper>
        <div className="flex items-center justify-center min-h-[400px]">
          <LoadingSpinner size="lg" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper>
      <div className="container mx-auto px-4 py-8 space-y-8">
        {/* Header */}
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Export Data</h1>
            <p className="text-muted-foreground">
              Download your job matches, application logs, and analytics reports
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => fetchExports(false)}
              disabled={refreshing}
            >
              <RefreshCw className={cn("mr-2 h-4 w-4", refreshing && "animate-spin")} />
              Refresh
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <Download className="h-5 w-5 text-blue-500" />
                <div>
                  <p className="text-sm font-medium">Total Exports</p>
                  <p className="text-2xl font-bold">{stats.totalExports}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <Clock className="h-5 w-5 text-yellow-500" />
                <div>
                  <p className="text-sm font-medium">In Progress</p>
                  <p className="text-2xl font-bold">{stats.activeExports}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-green-500" />
                <div>
                  <p className="text-sm font-medium">Completed</p>
                  <p className="text-2xl font-bold">{stats.completedExports}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <XCircle className="h-5 w-5 text-red-500" />
                <div>
                  <p className="text-sm font-medium">Failed</p>
                  <p className="text-2xl font-bold">{stats.failedExports}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Content */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="create">Create Export</TabsTrigger>
            <TabsTrigger value="history">Export History</TabsTrigger>
          </TabsList>

          {/* Create Export Tab */}
          <TabsContent value="create" className="space-y-6">
            {/* Quick Export Section */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Download className="h-5 w-5" />
                  Quick Export
                </CardTitle>
                <CardDescription>
                  Instant downloads for common export needs
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <Card className="border-2 border-dashed hover:border-green-300 transition-colors">
                    <CardContent className="p-6 text-center">
                      <Table className="h-12 w-12 mx-auto text-green-500 mb-4" />
                      <h3 className="font-semibold mb-2">Job Matches CSV</h3>
                      <p className="text-sm text-muted-foreground mb-4">
                        Download all your job matches as a CSV file
                      </p>
                      <Button 
                        onClick={() => handleQuickExport("csv")}
                        disabled={exportingQuick === "csv"}
                        className="w-full"
                      >
                        {exportingQuick === "csv" ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Exporting...
                          </>
                        ) : (
                          <>
                            <Download className="mr-2 h-4 w-4" />
                            Export CSV
                          </>
                        )}
                      </Button>
                    </CardContent>
                  </Card>

                  <Card className="border-2 border-dashed hover:border-red-300 transition-colors">
                    <CardContent className="p-6 text-center">
                      <FileText className="h-12 w-12 mx-auto text-red-500 mb-4" />
                      <h3 className="font-semibold mb-2">Application Logs PDF</h3>
                      <p className="text-sm text-muted-foreground mb-4">
                        Download your application history as a PDF report
                      </p>
                      <Button 
                        onClick={() => handleQuickExport("pdf")}
                        disabled={exportingQuick === "pdf"}
                        className="w-full"
                      >
                        {exportingQuick === "pdf" ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Exporting...
                          </>
                        ) : (
                          <>
                            <Download className="mr-2 h-4 w-4" />
                            Export PDF
                          </>
                        )}
                      </Button>
                    </CardContent>
                  </Card>
                </div>
              </CardContent>
            </Card>

            {/* Advanced Export Section */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="h-5 w-5" />
                  Advanced Export
                </CardTitle>
                <CardDescription>
                  Customize your export with filters, formats, and templates
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
                  <DialogTrigger asChild>
                    <Button>
                      <Plus className="mr-2 h-4 w-4" />
                      Create Custom Export
                    </Button>
                  </DialogTrigger>
                  <DialogContent className="max-w-2xl">
                    <DialogHeader>
                      <DialogTitle>Create Custom Export</DialogTitle>
                      <DialogDescription>
                        Configure your export with advanced options and filters
                      </DialogDescription>
                    </DialogHeader>
                    
                    <div className="space-y-6">
                      {/* Export Type and Format */}
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <Label>Export Type</Label>
                          <Select 
                            value={form.exportType} 
                            onValueChange={(value) => setForm(prev => ({ ...prev, exportType: value as ExportType }))}
                          >
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value={ExportType.JOB_MATCHES}>Job Matches</SelectItem>
                              <SelectItem value={ExportType.APPLICATION_LOGS}>Application Logs</SelectItem>
                              <SelectItem value={ExportType.RESUMES_DATA}>Resume Data</SelectItem>
                              <SelectItem value={ExportType.ANALYTICS_REPORT}>Analytics Report</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        
                        <div>
                          <Label>Format</Label>
                          <Select 
                            value={form.exportFormat} 
                            onValueChange={(value) => setForm(prev => ({ ...prev, exportFormat: value as ExportFormat }))}
                          >
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value={ExportFormat.CSV}>CSV</SelectItem>
                              <SelectItem value={ExportFormat.PDF}>PDF</SelectItem>
                              <SelectItem value={ExportFormat.EXCEL}>Excel</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>

                      {/* Filters Section */}
                      <Collapsible>
                        <CollapsibleTrigger asChild>
                          <Button variant="outline" className="w-full justify-between">
                            <span className="flex items-center gap-2">
                              <Filter className="h-4 w-4" />
                              Filters (Optional)
                            </span>
                          </Button>
                        </CollapsibleTrigger>
                        <CollapsibleContent className="space-y-4 mt-4">
                          <div className="grid grid-cols-2 gap-4">
                            <div>
                              <Label>Date From</Label>
                              <Input 
                                type="date"
                                value={form.filters.dateFrom || ""}
                                onChange={(e) => setForm(prev => ({ 
                                  ...prev, 
                                  filters: { ...prev.filters, dateFrom: e.target.value }
                                }))}
                              />
                            </div>
                            <div>
                              <Label>Date To</Label>
                              <Input 
                                type="date"
                                value={form.filters.dateTo || ""}
                                onChange={(e) => setForm(prev => ({ 
                                  ...prev, 
                                  filters: { ...prev.filters, dateTo: e.target.value }
                                }))}
                              />
                            </div>
                          </div>
                          
                          {form.exportType === ExportType.JOB_MATCHES && (
                            <div className="grid grid-cols-2 gap-4">
                              <div>
                                <Label>Min Match Score (%)</Label>
                                <Input 
                                  type="number"
                                  min="0"
                                  max="100"
                                  value={form.filters.minScore || ""}
                                  onChange={(e) => setForm(prev => ({ 
                                    ...prev, 
                                    filters: { ...prev.filters, minScore: parseInt(e.target.value) || undefined }
                                  }))}
                                />
                              </div>
                              <div className="flex items-center space-x-2 mt-6">
                                <Switch
                                  checked={form.filters.remoteOnly || false}
                                  onCheckedChange={(checked) => setForm(prev => ({ 
                                    ...prev, 
                                    filters: { ...prev.filters, remoteOnly: checked }
                                  }))}
                                />
                                <Label>Remote jobs only</Label>
                              </div>
                            </div>
                          )}
                        </CollapsibleContent>
                      </Collapsible>

                      {/* Options Section */}
                      <Collapsible>
                        <CollapsibleTrigger asChild>
                          <Button variant="outline" className="w-full justify-between">
                            <span className="flex items-center gap-2">
                              <Settings className="h-4 w-4" />
                              Export Options
                            </span>
                          </Button>
                        </CollapsibleTrigger>
                        <CollapsibleContent className="space-y-4 mt-4">
                          {form.exportFormat === ExportFormat.PDF && (
                            <div className="space-y-4">
                              <div className="grid grid-cols-2 gap-4">
                                <div>
                                  <Label>Template</Label>
                                  <Select 
                                    value={form.options.template} 
                                    onValueChange={(value) => setForm(prev => ({ 
                                      ...prev, 
                                      options: { ...prev.options, template: value }
                                    }))}
                                  >
                                    <SelectTrigger>
                                      <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                      <SelectItem value="professional">Professional</SelectItem>
                                      <SelectItem value="minimal">Minimal</SelectItem>
                                      <SelectItem value="detailed">Detailed</SelectItem>
                                    </SelectContent>
                                  </Select>
                                </div>
                                
                                <div>
                                  <Label>Color Scheme</Label>
                                  <Select 
                                    value={form.options.colorScheme} 
                                    onValueChange={(value) => setForm(prev => ({ 
                                      ...prev, 
                                      options: { ...prev.options, colorScheme: value }
                                    }))}
                                  >
                                    <SelectTrigger>
                                      <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                      <SelectItem value="blue">Blue</SelectItem>
                                      <SelectItem value="green">Green</SelectItem>
                                      <SelectItem value="purple">Purple</SelectItem>
                                      <SelectItem value="grayscale">Grayscale</SelectItem>
                                    </SelectContent>
                                  </Select>
                                </div>
                              </div>
                              
                              <div className="space-y-2">
                                <div className="flex items-center space-x-2">
                                  <Switch
                                    checked={form.options.includeCoverPage || false}
                                    onCheckedChange={(checked) => setForm(prev => ({ 
                                      ...prev, 
                                      options: { ...prev.options, includeCoverPage: checked }
                                    }))}
                                  />
                                  <Label>Include cover page</Label>
                                </div>
                                
                                <div className="flex items-center space-x-2">
                                  <Switch
                                    checked={form.options.includeSummary || false}
                                    onCheckedChange={(checked) => setForm(prev => ({ 
                                      ...prev, 
                                      options: { ...prev.options, includeSummary: checked }
                                    }))}
                                  />
                                  <Label>Include summary section</Label>
                                </div>
                                
                                <div className="flex items-center space-x-2">
                                  <Switch
                                    checked={form.options.includeCharts || false}
                                    onCheckedChange={(checked) => setForm(prev => ({ 
                                      ...prev, 
                                      options: { ...prev.options, includeCharts: checked }
                                    }))}
                                  />
                                  <Label>Include charts and graphs</Label>
                                </div>
                              </div>
                            </div>
                          )}
                          
                          {form.exportFormat === ExportFormat.CSV && (
                            <div className="grid grid-cols-2 gap-4">
                              <div>
                                <Label>Delimiter</Label>
                                <Select 
                                  value={form.options.delimiter} 
                                  onValueChange={(value) => setForm(prev => ({ 
                                    ...prev, 
                                    options: { ...prev.options, delimiter: value }
                                  }))}
                                >
                                  <SelectTrigger>
                                    <SelectValue />
                                  </SelectTrigger>
                                  <SelectContent>
                                    <SelectItem value=",">,  (Comma)</SelectItem>
                                    <SelectItem value=";">; (Semicolon)</SelectItem>
                                    <SelectItem value="\t">⇥ (Tab)</SelectItem>
                                  </SelectContent>
                                </Select>
                              </div>
                              
                              <div className="flex items-center space-x-2 mt-6">
                                <Switch
                                  checked={form.options.includeHeaders !== false}
                                  onCheckedChange={(checked) => setForm(prev => ({ 
                                    ...prev, 
                                    options: { ...prev.options, includeHeaders: checked }
                                  }))}
                                />
                                <Label>Include headers</Label>
                              </div>
                            </div>
                          )}
                        </CollapsibleContent>
                      </Collapsible>
                    </div>
                    
                    <DialogFooter>
                      <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                        Cancel
                      </Button>
                      <Button onClick={handleCreateExport}>
                        Create Export
                      </Button>
                    </DialogFooter>
                  </DialogContent>
                </Dialog>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Export History Tab */}
          <TabsContent value="history" className="space-y-6">
            {exports.length === 0 ? (
              <Card>
                <CardContent className="p-12 text-center">
                  <Download className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                  <h3 className="text-lg font-semibold mb-2">No exports yet</h3>
                  <p className="text-muted-foreground mb-4">
                    Create your first export to see it here
                  </p>
                  <Button onClick={() => setActiveTab("create")}>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Export
                  </Button>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {exports.map((exportItem) => (
                  <Card key={exportItem.id} className="hover:shadow-md transition-shadow">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4 flex-1">
                          {getExportFormatIcon(exportItem.export_format)}
                          
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <h3 className="font-medium truncate">
                                {getExportTypeDisplayName(exportItem.export_type)}
                              </h3>
                              {getStatusBadge(exportItem.status)}
                            </div>
                            
                            <div className="flex items-center gap-4 text-sm text-muted-foreground">
                              <span>
                                {exportItem.export_format.toUpperCase()}
                              </span>
                              <span>
                                {new Date(exportItem.requested_at).toLocaleDateString()}
                              </span>
                              {exportItem.file_size && (
                                <span>
                                  {formatFileSize(exportItem.file_size)}
                                </span>
                              )}
                              {exportItem.record_count && (
                                <span>
                                  {exportItem.record_count} records
                                </span>
                              )}
                            </div>
                            
                            {exportItem.error_message && (
                              <Alert className="mt-2">
                                <AlertCircle className="h-4 w-4" />
                                <AlertDescription>
                                  {exportItem.error_message}
                                </AlertDescription>
                              </Alert>
                            )}
                          </div>
                        </div>
                        
                        <div className="flex items-center gap-2">
                          {exportItem.status === ExportStatus.PROCESSING && (
                            <div className="flex items-center gap-2 text-blue-600">
                              <Loader2 className="h-4 w-4 animate-spin" />
                              <span className="text-sm">Processing...</span>
                            </div>
                          )}
                          
                          {exportItem.status === ExportStatus.COMPLETED && (
                            <Button 
                              size="sm"
                              onClick={() => handleDownload(exportItem.id, exportItem.filename)}
                            >
                              <Download className="mr-2 h-4 w-4" />
                              Download
                            </Button>
                          )}
                          
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleDelete(exportItem.id)}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </PageWrapper>
  );
};

export default ExportLogs; 