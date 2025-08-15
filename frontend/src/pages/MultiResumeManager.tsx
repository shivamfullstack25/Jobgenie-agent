/**
 * Multi-Resume Manager Page for JobGenie Frontend.
 * 
 * Comprehensive interface for managing multiple resumes including upload,
 * viewing, editing, setting defaults, and deletion with modern UI/UX patterns.
 */

import React, { useState, useEffect, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  FileText, 
  Upload, 
  Search, 
  Filter, 
  Grid3X3, 
  List, 
  Plus,
  AlertCircle,
  CheckCircle2,
  RefreshCw,
  Download,
  Star,
  Brain,
  BarChart3,
  Settings,
  Eye,
  Edit3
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
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import ResumeUpload from "@/components/ResumeUpload";
import ResumeCard from "@/components/ResumeCard";
import {
  getAllUserResumes,
  setDefaultResume,
  deleteResume,
  downloadResume,
  updateResumeMetadata,
  getResumeDetails,
  type UserResume,
  type UserResumeListResponse,
  type ResumeUpdateRequest
} from "@/api/resumeApi";

interface FilterState {
  search: string;
  sortBy: 'name' | 'date' | 'usage' | 'size';
  sortOrder: 'asc' | 'desc';
  showInactive: boolean;
  tagFilter: string;
}

interface EditResumeData {
  resume: UserResume;
  tags: string[];
  description: string;
  isActive: boolean;
}

export const MultiResumeManager: React.FC = () => {
  // State management
  const [resumes, setResumes] = useState<UserResume[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [showUpload, setShowUpload] = useState(false);
  const [selectedResume, setSelectedResume] = useState<UserResume | null>(null);
  const [editingResume, setEditingResume] = useState<EditResumeData | null>(null);
  const [stats, setStats] = useState({
    total: 0,
    defaultId: null as string | null,
    totalSize: 0,
    analyzed: 0,
    totalApplications: 0
  });

  // Filter state
  const [filters, setFilters] = useState<FilterState>({
    search: '',
    sortBy: 'date',
    sortOrder: 'desc',
    showInactive: false,
    tagFilter: ''
  });

  // Fetch resumes
  const fetchResumes = useCallback(async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      else setRefreshing(true);
      
      setError(null);
      
      const response: UserResumeListResponse = await getAllUserResumes(filters.showInactive);
      
      setResumes(response.resumes);
      setStats({
        total: response.total_count,
        defaultId: response.default_resume_id || null,
        totalSize: response.resumes.reduce((sum, r) => sum + r.file_size_mb, 0),
        analyzed: response.resumes.filter(r => r.is_analyzed).length,
        totalApplications: response.resumes.reduce((sum, r) => sum + r.application_count, 0)
      });
      
    } catch (error: any) {
      setError(error.message || 'Failed to fetch resumes');
      toast({
        title: "Error",
        description: error.message || 'Failed to fetch resumes',
        variant: "destructive"
      });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [filters.showInactive]);

  // Initial load
  useEffect(() => {
    fetchResumes();
  }, [fetchResumes]);

  // Handle actions
  const handleSetDefault = async (resumeId: string) => {
    try {
      await setDefaultResume(resumeId);
      toast({
        title: "Success",
        description: "Default resume updated successfully",
      });
      await fetchResumes(false);
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to set default resume",
        variant: "destructive"
      });
    }
  };

  const handleDelete = async (resumeId: string) => {
    try {
      await deleteResume(resumeId);
      toast({
        title: "Success",
        description: "Resume deleted successfully",
      });
      await fetchResumes(false);
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to delete resume",
        variant: "destructive"
      });
    }
  };

  const handleDownload = async (resumeId: string, filename: string) => {
    try {
      await downloadResume(resumeId, filename);
      toast({
        title: "Success",
        description: "Resume downloaded successfully",
      });
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to download resume",
        variant: "destructive"
      });
    }
  };

  const handleEditResume = (resume: UserResume) => {
    setEditingResume({
      resume,
      tags: resume.tags || [],
      description: resume.description || '',
      isActive: resume.is_active
    });
  };

  const handleSaveEdit = async () => {
    if (!editingResume) return;

    try {
      const updateData: ResumeUpdateRequest = {
        tags: editingResume.tags,
        description: editingResume.description || undefined,
        is_active: editingResume.isActive
      };

      await updateResumeMetadata(editingResume.resume.id, updateData);
      
      toast({
        title: "Success",
        description: "Resume updated successfully",
      });
      
      setEditingResume(null);
      await fetchResumes(false);
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to update resume",
        variant: "destructive"
      });
    }
  };

  const handleViewResume = async (resume: UserResume) => {
    try {
      const details = await getResumeDetails(resume.id);
      setSelectedResume(details);
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to load resume details",
        variant: "destructive"
      });
    }
  };

  // Filter and sort resumes
  const filteredAndSortedResumes = React.useMemo(() => {
    let filtered = resumes.filter(resume => {
      // Search filter
      if (filters.search) {
        const searchTerm = filters.search.toLowerCase();
        const matchesName = resume.filename.toLowerCase().includes(searchTerm);
        const matchesDescription = resume.description?.toLowerCase().includes(searchTerm);
        const matchesTags = resume.tags?.some(tag => tag.toLowerCase().includes(searchTerm));
        const matchesSkills = resume.skills_extracted?.some(skill => skill.toLowerCase().includes(searchTerm));
        
        if (!matchesName && !matchesDescription && !matchesTags && !matchesSkills) {
          return false;
        }
      }

      // Tag filter
      if (filters.tagFilter) {
        const hasTag = resume.tags?.some(tag => 
          tag.toLowerCase().includes(filters.tagFilter.toLowerCase())
        );
        if (!hasTag) return false;
      }

      return true;
    });

    // Sort
    filtered.sort((a, b) => {
      let comparison = 0;
      
      switch (filters.sortBy) {
        case 'name':
          comparison = a.filename.localeCompare(b.filename);
          break;
        case 'date':
          comparison = new Date(a.uploaded_at).getTime() - new Date(b.uploaded_at).getTime();
          break;
        case 'usage':
          comparison = a.application_count - b.application_count;
          break;
        case 'size':
          comparison = a.file_size_mb - b.file_size_mb;
          break;
      }
      
      return filters.sortOrder === 'desc' ? -comparison : comparison;
    });

    return filtered;
  }, [resumes, filters]);

  // Get all unique tags
  const allTags = React.useMemo(() => {
    const tagSet = new Set<string>();
    resumes.forEach(resume => {
      resume.tags?.forEach(tag => tagSet.add(tag));
    });
    return Array.from(tagSet).sort();
  }, [resumes]);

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
            <h1 className="text-3xl font-bold tracking-tight">Resume Manager</h1>
            <p className="text-muted-foreground">
              Manage your resumes, set defaults, and track application usage
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => fetchResumes(false)}
              disabled={refreshing}
            >
              <RefreshCw className={cn("mr-2 h-4 w-4", refreshing && "animate-spin")} />
              Refresh
            </Button>
            
            <Dialog open={showUpload} onOpenChange={setShowUpload}>
              <DialogTrigger asChild>
                <Button>
                  <Plus className="mr-2 h-4 w-4" />
                  Upload Resume
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-2xl">
                <DialogHeader>
                  <DialogTitle>Upload New Resume</DialogTitle>
                  <DialogDescription>
                    Add a new resume to your collection with optional tags and description.
                  </DialogDescription>
                </DialogHeader>
                <ResumeUpload
                  onUploadSuccess={async () => {
                    setShowUpload(false);
                    await fetchResumes(false);
                  }}
                  onUploadError={(error) => {
                    toast({
                      title: "Upload failed",
                      description: error,
                      variant: "destructive"
                    });
                  }}
                />
              </DialogContent>
            </Dialog>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-blue-500" />
                <div>
                  <p className="text-sm font-medium">Total Resumes</p>
                  <p className="text-2xl font-bold">{stats.total}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-green-500" />
                <div>
                  <p className="text-sm font-medium">AI Analyzed</p>
                  <p className="text-2xl font-bold">{stats.analyzed}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-purple-500" />
                <div>
                  <p className="text-sm font-medium">Total Applications</p>
                  <p className="text-2xl font-bold">{stats.totalApplications}</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-2">
                <Download className="h-5 w-5 text-orange-500" />
                <div>
                  <p className="text-sm font-medium">Storage Used</p>
                  <p className="text-2xl font-bold">{stats.totalSize.toFixed(1)}MB</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Error Display */}
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Filters and Controls */}
        <Card>
          <CardContent className="p-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div className="flex flex-col gap-4 md:flex-row md:items-center">
                {/* Search */}
                <div className="relative min-w-[300px]">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                  <Input
                    placeholder="Search resumes..."
                    value={filters.search}
                    onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
                    className="pl-10"
                  />
                </div>

                {/* Tag Filter */}
                <Select
                  value={filters.tagFilter}
                  onValueChange={(value) => setFilters(prev => ({ ...prev, tagFilter: value }))}
                >
                  <SelectTrigger className="min-w-[150px]">
                    <SelectValue placeholder="Filter by tag" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="">All tags</SelectItem>
                    {allTags.map(tag => (
                      <SelectItem key={tag} value={tag}>{tag}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {/* Sort */}
                <Select
                  value={`${filters.sortBy}-${filters.sortOrder}`}
                  onValueChange={(value) => {
                    const [sortBy, sortOrder] = value.split('-') as [typeof filters.sortBy, typeof filters.sortOrder];
                    setFilters(prev => ({ ...prev, sortBy, sortOrder }));
                  }}
                >
                  <SelectTrigger className="min-w-[150px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="date-desc">Newest first</SelectItem>
                    <SelectItem value="date-asc">Oldest first</SelectItem>
                    <SelectItem value="name-asc">Name A-Z</SelectItem>
                    <SelectItem value="name-desc">Name Z-A</SelectItem>
                    <SelectItem value="usage-desc">Most used</SelectItem>
                    <SelectItem value="usage-asc">Least used</SelectItem>
                    <SelectItem value="size-desc">Largest first</SelectItem>
                    <SelectItem value="size-asc">Smallest first</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* View Mode Toggle */}
              <div className="flex items-center gap-2">
                <Button
                  variant={viewMode === 'grid' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setViewMode('grid')}
                >
                  <Grid3X3 className="h-4 w-4" />
                </Button>
                <Button
                  variant={viewMode === 'list' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setViewMode('list')}
                >
                  <List className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Resumes Display */}
        {filteredAndSortedResumes.length === 0 ? (
          <Card>
            <CardContent className="p-12 text-center">
              <FileText className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-semibold mb-2">No resumes found</h3>
              <p className="text-muted-foreground mb-4">
                {resumes.length === 0 
                  ? "Get started by uploading your first resume"
                  : "Try adjusting your search or filter criteria"
                }
              </p>
              {resumes.length === 0 && (
                <Button onClick={() => setShowUpload(true)}>
                  <Upload className="mr-2 h-4 w-4" />
                  Upload Your First Resume
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className={cn(
            viewMode === 'grid' 
              ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
              : "space-y-4"
          )}>
            {filteredAndSortedResumes.map((resume) => (
              <ResumeCard
                key={resume.id}
                resume={resume}
                onSetDefault={handleSetDefault}
                onDelete={handleDelete}
                onDownload={handleDownload}
                onEdit={handleEditResume}
                onView={handleViewResume}
                compact={viewMode === 'list'}
              />
            ))}
          </div>
        )}

        {/* Edit Resume Dialog */}
        <Dialog open={!!editingResume} onOpenChange={(open) => !open && setEditingResume(null)}>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>Edit Resume</DialogTitle>
              <DialogDescription>
                Update tags, description, and status for {editingResume?.resume.filename}
              </DialogDescription>
            </DialogHeader>
            
            {editingResume && (
              <div className="space-y-4">
                <div>
                  <Label>Tags</Label>
                  <Input
                    placeholder="Enter tags separated by commas"
                    value={editingResume.tags.join(', ')}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      tags: e.target.value.split(',').map(t => t.trim()).filter(t => t)
                    })}
                  />
                </div>
                
                <div>
                  <Label>Description</Label>
                  <Textarea
                    placeholder="Brief description of this resume's purpose..."
                    value={editingResume.description}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      description: e.target.value
                    })}
                    className="min-h-[80px]"
                  />
                </div>
                
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="isActive"
                    checked={editingResume.isActive}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      isActive: e.target.checked
                    })}
                  />
                  <Label htmlFor="isActive">Active (available for job applications)</Label>
                </div>
              </div>
            )}
            
            <DialogFooter>
              <Button variant="outline" onClick={() => setEditingResume(null)}>
                Cancel
              </Button>
              <Button onClick={handleSaveEdit}>
                Save Changes
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* View Resume Details Dialog */}
        <Dialog open={!!selectedResume} onOpenChange={(open) => !open && setSelectedResume(null)}>
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                {selectedResume?.filename}
              </DialogTitle>
              <DialogDescription>
                Detailed resume information and analysis results
              </DialogDescription>
            </DialogHeader>
            
            {selectedResume && (
              <div className="space-y-6">
                {/* Basic Info */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className="text-sm font-medium">File Size</Label>
                    <p className="text-sm text-muted-foreground">{selectedResume.file_size_mb} MB</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Uploaded</Label>
                    <p className="text-sm text-muted-foreground">
                      {new Date(selectedResume.uploaded_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Applications</Label>
                    <p className="text-sm text-muted-foreground">{selectedResume.application_count}</p>
                  </div>
                  <div>
                    <Label className="text-sm font-medium">Downloads</Label>
                    <p className="text-sm text-muted-foreground">{selectedResume.download_count}</p>
                  </div>
                </div>

                {/* Status Badges */}
                <div className="flex gap-2">
                  {selectedResume.is_default && (
                    <Badge variant="default">
                      <Star className="h-3 w-3 mr-1" />
                      Default Resume
                    </Badge>
                  )}
                  {selectedResume.is_analyzed && (
                    <Badge variant="outline" className="border-green-200 text-green-700">
                      <Brain className="h-3 w-3 mr-1" />
                      AI Analyzed
                    </Badge>
                  )}
                  <Badge variant="outline" className={selectedResume.is_active ? "border-green-200 text-green-700" : "border-gray-200 text-gray-500"}>
                    {selectedResume.is_active ? "Active" : "Inactive"}
                  </Badge>
                </div>

                {/* Description */}
                {selectedResume.description && (
                  <div>
                    <Label className="text-sm font-medium">Description</Label>
                    <p className="text-sm text-muted-foreground mt-1">{selectedResume.description}</p>
                  </div>
                )}

                {/* Tags */}
                {selectedResume.tags && selectedResume.tags.length > 0 && (
                  <div>
                    <Label className="text-sm font-medium">Tags</Label>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {selectedResume.tags.map((tag, index) => (
                        <Badge key={index} variant="secondary">{tag}</Badge>
                      ))}
                    </div>
                  </div>
                )}

                {/* Extracted Skills */}
                {selectedResume.skills_extracted && selectedResume.skills_extracted.length > 0 && (
                  <div>
                    <Label className="text-sm font-medium">AI-Extracted Skills</Label>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {selectedResume.skills_extracted.map((skill, index) => (
                        <Badge key={index} variant="outline" className="bg-green-50 border-green-200 text-green-700">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
            
            <DialogFooter>
              <Button variant="outline" onClick={() => setSelectedResume(null)}>
                Close
              </Button>
              {selectedResume && (
                <Button onClick={() => handleDownload(selectedResume.id, selectedResume.filename)}>
                  <Download className="mr-2 h-4 w-4" />
                  Download
                </Button>
              )}
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </PageWrapper>
  );
};

export default MultiResumeManager; 