/**
 * Resume Upload Component for JobGenie Frontend.
 * 
 * Provides a beautiful drag-and-drop interface for uploading resumes
 * with validation, progress tracking, tag management, and modern UI.
 */

import React, { useState, useCallback, useRef } from "react";
import { useDropzone } from "react-dropzone";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Upload, 
  FileText, 
  Check, 
  X, 
  AlertCircle, 
  Plus,
  Loader2,
  File,
  Tag
} from "lucide-react";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { uploadResumeWithMetadata, validateResumeFile } from "@/api/resumeApi";

interface ResumeUploadProps {
  onUploadSuccess?: (resumeData: any) => void;
  onUploadError?: (error: string) => void;
  className?: string;
  maxSizeMB?: number;
  allowMultiple?: boolean;
}

interface UploadState {
  file: File | null;
  progress: number;
  uploading: boolean;
  error: string | null;
  success: boolean;
}

export const ResumeUpload: React.FC<ResumeUploadProps> = ({
  onUploadSuccess,
  onUploadError,
  className,
  maxSizeMB = 10,
  allowMultiple = false
}) => {
  const [uploadState, setUploadState] = useState<UploadState>({
    file: null,
    progress: 0,
    uploading: false,
    error: null,
    success: false
  });
  
  const [tags, setTags] = useState<string[]>([]);
  const [currentTag, setCurrentTag] = useState("");
  const [description, setDescription] = useState("");
  const tagInputRef = useRef<HTMLInputElement>(null);

  // File validation and handling
  const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
    if (rejectedFiles.length > 0) {
      const rejection = rejectedFiles[0];
      const errorMessage = rejection.errors[0]?.message || "File was rejected";
      setUploadState(prev => ({ ...prev, error: errorMessage, success: false }));
      return;
    }

    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      
      // Additional validation
      const validation = validateResumeFile(file, maxSizeMB);
      if (!validation.valid) {
        setUploadState(prev => ({ 
          ...prev, 
          error: validation.error || "Invalid file", 
          success: false 
        }));
        return;
      }

      setUploadState(prev => ({
        ...prev,
        file,
        error: null,
        success: false,
        progress: 0
      }));
    }
  }, [maxSizeMB]);

  const { getRootProps, getInputProps, isDragActive, isDragAccept, isDragReject } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/msword': ['.doc'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
      'application/rtf': ['.rtf']
    },
    maxSize: maxSizeMB * 1024 * 1024,
    multiple: allowMultiple,
    disabled: uploadState.uploading
  });

  // Tag management
  const addTag = useCallback(() => {
    const trimmedTag = currentTag.trim();
    if (trimmedTag && !tags.includes(trimmedTag) && tags.length < 10) {
      setTags(prev => [...prev, trimmedTag]);
      setCurrentTag("");
    }
  }, [currentTag, tags]);

  const removeTag = useCallback((tagToRemove: string) => {
    setTags(prev => prev.filter(tag => tag !== tagToRemove));
  }, []);

  const handleTagKeyPress = useCallback((e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      addTag();
    }
  }, [addTag]);

  // Upload handling
  const handleUpload = async () => {
    if (!uploadState.file) {
      toast({
        title: "No file selected",
        description: "Please select a resume file to upload.",
        variant: "destructive"
      });
      return;
    }

    setUploadState(prev => ({ ...prev, uploading: true, progress: 0, error: null }));

    try {
      // Simulate progress for better UX
      const progressInterval = setInterval(() => {
        setUploadState(prev => ({
          ...prev,
          progress: Math.min(prev.progress + Math.random() * 20, 85)
        }));
      }, 200);

      const response = await uploadResumeWithMetadata(
        uploadState.file,
        tags,
        description || undefined
      );

      clearInterval(progressInterval);
      
      setUploadState(prev => ({
        ...prev,
        progress: 100,
        uploading: false,
        success: true,
        error: null
      }));

      toast({
        title: "Resume uploaded successfully!",
        description: `${uploadState.file.name} has been uploaded and is being processed.`,
        variant: "default"
      });

      // Reset form
      setTimeout(() => {
        setUploadState({
          file: null,
          progress: 0,
          uploading: false,
          error: null,
          success: false
        });
        setTags([]);
        setDescription("");
      }, 2000);

      if (onUploadSuccess) {
        onUploadSuccess(response);
      }

    } catch (error: any) {
      setUploadState(prev => ({
        ...prev,
        uploading: false,
        progress: 0,
        error: error.message || "Upload failed"
      }));

      toast({
        title: "Upload failed",
        description: error.message || "Failed to upload resume. Please try again.",
        variant: "destructive"
      });

      if (onUploadError) {
        onUploadError(error.message);
      }
    }
  };

  const clearFile = () => {
    setUploadState({
      file: null,
      progress: 0,
      uploading: false,
      error: null,
      success: false
    });
  };

  const getDropzoneClassName = () => {
    return cn(
      "border-2 border-dashed rounded-lg p-8 text-center transition-all duration-200 cursor-pointer",
      "hover:border-primary/50 hover:bg-primary/5",
      {
        "border-primary bg-primary/10": isDragActive && isDragAccept,
        "border-red-500 bg-red-50": isDragActive && isDragReject,
        "border-green-500 bg-green-50": uploadState.success,
        "border-red-500 bg-red-50": uploadState.error,
        "border-gray-300": !isDragActive && !uploadState.error && !uploadState.success,
        "cursor-not-allowed opacity-50": uploadState.uploading
      }
    );
  };

  const getFileIcon = (filename: string) => {
    const extension = filename.toLowerCase().split('.').pop();
    switch (extension) {
      case 'pdf':
        return <FileText className="h-8 w-8 text-red-500" />;
      case 'doc':
      case 'docx':
        return <File className="h-8 w-8 text-blue-500" />;
      case 'txt':
        return <FileText className="h-8 w-8 text-gray-500" />;
      case 'rtf':
        return <FileText className="h-8 w-8 text-purple-500" />;
      default:
        return <File className="h-8 w-8 text-gray-500" />;
    }
  };

  return (
    <Card className={cn("w-full", className)}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Upload className="h-5 w-5" />
          Upload Resume
        </CardTitle>
        <CardDescription>
          Upload your resume in PDF, DOCX, DOC, TXT, or RTF format (max {maxSizeMB}MB)
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* File Upload Area */}
        <div
          {...getRootProps()}
          className={getDropzoneClassName()}
        >
          <input {...getInputProps()} />
          
          {uploadState.uploading ? (
            <div className="space-y-4">
              <Loader2 className="h-12 w-12 mx-auto text-primary animate-spin" />
              <div className="space-y-2">
                <p className="text-sm font-medium">Uploading {uploadState.file?.name}...</p>
                <Progress value={uploadState.progress} className="w-full max-w-xs mx-auto" />
                <p className="text-xs text-muted-foreground">{Math.round(uploadState.progress)}% complete</p>
              </div>
            </div>
          ) : uploadState.success ? (
            <div className="space-y-4">
              <div className="flex items-center justify-center">
                <div className="rounded-full bg-green-100 p-3">
                  <Check className="h-8 w-8 text-green-600" />
                </div>
              </div>
              <div>
                <p className="text-sm font-medium text-green-700">Upload successful!</p>
                <p className="text-xs text-green-600">Your resume is being processed</p>
              </div>
            </div>
          ) : uploadState.file ? (
            <div className="space-y-4">
              <div className="flex items-center justify-center gap-3">
                {getFileIcon(uploadState.file.name)}
                <div className="text-left">
                  <p className="text-sm font-medium">{uploadState.file.name}</p>
                  <p className="text-xs text-muted-foreground">
                    {(uploadState.file.size / (1024 * 1024)).toFixed(2)} MB
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    clearFile();
                  }}
                  className="ml-auto"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <Upload className="h-12 w-12 mx-auto text-muted-foreground" />
              <div className="space-y-2">
                <p className="text-sm font-medium">
                  {isDragActive
                    ? "Drop your resume here..."
                    : "Drop your resume here, or click to browse"}
                </p>
                <p className="text-xs text-muted-foreground">
                  Supports PDF, DOCX, DOC, TXT, RTF (max {maxSizeMB}MB)
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Error Display */}
        {uploadState.error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{uploadState.error}</AlertDescription>
          </Alert>
        )}

        {/* Tags Section */}
        <div className="space-y-3">
          <Label htmlFor="tags" className="flex items-center gap-2">
            <Tag className="h-4 w-4" />
            Tags (optional)
          </Label>
          <div className="flex flex-wrap gap-2 mb-2">
            {tags.map((tag, index) => (
              <Badge
                key={index}
                variant="secondary"
                className="flex items-center gap-1 px-2 py-1"
              >
                {tag}
                <button
                  onClick={() => removeTag(tag)}
                  className="ml-1 hover:text-red-500 transition-colors"
                >
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            ))}
          </div>
          <div className="flex gap-2">
            <Input
              ref={tagInputRef}
              id="tags"
              placeholder="Add tags (e.g., Software Engineer, Python)"
              value={currentTag}
              onChange={(e) => setCurrentTag(e.target.value)}
              onKeyPress={handleTagKeyPress}
              disabled={uploadState.uploading || tags.length >= 10}
              className="flex-1"
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={addTag}
              disabled={!currentTag.trim() || tags.length >= 10 || uploadState.uploading}
            >
              <Plus className="h-4 w-4" />
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">
            Add up to 10 tags to categorize your resume (e.g., job roles, skills, industries)
          </p>
        </div>

        {/* Description Section */}
        <div className="space-y-2">
          <Label htmlFor="description">Description (optional)</Label>
          <Textarea
            id="description"
            placeholder="Brief description of this resume's purpose or target roles..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            disabled={uploadState.uploading}
            className="min-h-[80px] resize-none"
            maxLength={500}
          />
          <p className="text-xs text-muted-foreground">
            {description.length}/500 characters
          </p>
        </div>

        {/* Upload Button */}
        <div className="flex gap-3">
          <Button
            onClick={handleUpload}
            disabled={!uploadState.file || uploadState.uploading || uploadState.success}
            className="flex-1"
          >
            {uploadState.uploading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Uploading...
              </>
            ) : uploadState.success ? (
              <>
                <Check className="mr-2 h-4 w-4" />
                Uploaded
              </>
            ) : (
              <>
                <Upload className="mr-2 h-4 w-4" />
                Upload Resume
              </>
            )}
          </Button>
          
          {uploadState.file && !uploadState.uploading && (
            <Button
              variant="outline"
              onClick={clearFile}
            >
              Clear
            </Button>
          )}
        </div>

        {/* Upload Guidelines */}
        <div className="bg-muted/50 rounded-lg p-4 space-y-2">
          <h4 className="text-sm font-medium">Upload Guidelines:</h4>
          <ul className="text-xs text-muted-foreground space-y-1">
            <li>• Ensure your resume is up-to-date and professionally formatted</li>
            <li>• Use clear section headers (Experience, Education, Skills, etc.)</li>
            <li>• Include relevant keywords for better job matching</li>
            <li>• Keep file size under {maxSizeMB}MB for optimal processing</li>
            <li>• Your first uploaded resume will be set as default automatically</li>
          </ul>
        </div>
      </CardContent>
    </Card>
  );
};

export default ResumeUpload; 