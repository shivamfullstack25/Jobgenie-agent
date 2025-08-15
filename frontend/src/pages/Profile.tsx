/**
 * Profile Management Page for JobGenie Frontend.
 * 
 * Comprehensive interface for managing user profile including:
 * - Avatar upload and management with drag-and-drop
 * - Personal information editing with validation
 * - Job preferences and skills management
 * - Privacy and notification settings
 * - Profile completion tracking with suggestions
 * - Responsive design with modern UI components
 */

import React, { useState, useEffect, useRef, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  User,
  Camera,
  Upload,
  Trash2,
  Save,
  Edit3,
  MapPin,
  Briefcase,
  GraduationCap,
  Phone,
  Mail,
  Globe,
  Github,
  Linkedin,
  Settings,
  Bell,
  Shield,
  CheckCircle2,
  AlertCircle,
  Star,
  Target,
  Clock,
  Award,
  Plus,
  X,
  RefreshCw,
  Eye,
  EyeOff,
  Loader2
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
import { Switch } from "@/components/ui/switch";
import { cn } from "@/lib/utils";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import {
  ProfileData,
  ProfileUpdateRequest,
  JobPreferencesRequest,
  NotificationPreferences,
  PrivacySettings,
  getProfile,
  updateProfile,
  uploadAvatar,
  deleteAvatar,
  updateJobPreferences,
  updateNotificationPreferences,
  updatePrivacySettings,
  getProfileCompletion,
  getUserInitials,
  getAvatarUrl,
  getCompletionColor,
  validateProfileUrl,
  formatExperience,
  getEducationDisplayName,
  validateAvatarFile,
  getProfileSuggestions
} from "@/api/profileApi";

export const Profile: React.FC = () => {
  // State management
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  
  // Form state
  const [editMode, setEditMode] = useState(false);
  const [formData, setFormData] = useState<ProfileUpdateRequest>({});
  const [jobPreferences, setJobPreferences] = useState<JobPreferencesRequest>({});
  const [notificationPrefs, setNotificationPrefs] = useState<NotificationPreferences>({
    email_notifications: true,
    browser_notifications: true,
    scheduler_notifications: true,
    application_notifications: true,
    job_match_notifications: true,
    marketing_emails: false
  });
  const [privacySettings, setPrivacySettings] = useState<PrivacySettings>({
    profile_visibility: "private",
    show_email: false,
    show_phone: false,
    show_location: true,
    allow_recruiter_contact: true
  });
  
  // Skills management
  const [newSkill, setNewSkill] = useState("");
  const [newLocation, setNewLocation] = useState("");
  
  // UI state
  const [activeTab, setActiveTab] = useState("personal");
  const [showAvatarDialog, setShowAvatarDialog] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  
  // Refs
  const fileInputRef = useRef<HTMLInputElement>(null);
  const dropZoneRef = useRef<HTMLDivElement>(null);

  // Fetch profile data
  const fetchProfile = useCallback(async () => {
    try {
      setLoading(true);
      const profileData = await getProfile();
      setProfile(profileData);
      
      // Initialize form data
      setFormData({
        first_name: profileData.first_name || "",
        last_name: profileData.last_name || "",
        display_name: profileData.display_name || "",
        bio: profileData.bio || "",
        current_position: profileData.current_position || "",
        current_company: profileData.current_company || "",
        years_of_experience: profileData.years_of_experience,
        education_level: profileData.education_level || "",
        phone_number: profileData.phone_number || "",
        linkedin_url: profileData.linkedin_url || "",
        github_url: profileData.github_url || "",
        portfolio_url: profileData.portfolio_url || ""
      });
      
      // Initialize job preferences
      setJobPreferences({
        preferred_locations: profileData.preferred_locations || [],
        preferred_job_types: profileData.preferred_job_types || [],
        preferred_industries: profileData.preferred_industries || [],
        skills: profileData.skills || [],
        salary_expectations: profileData.salary_expectations || {},
        job_preferences: profileData.job_preferences || {}
      });
      
      // Initialize preferences
      setNotificationPrefs({
        email_notifications: profileData.notification_preferences?.email_notifications ?? true,
        browser_notifications: profileData.notification_preferences?.browser_notifications ?? true,
        scheduler_notifications: profileData.notification_preferences?.scheduler_notifications ?? true,
        application_notifications: profileData.notification_preferences?.application_notifications ?? true,
        job_match_notifications: profileData.notification_preferences?.job_match_notifications ?? true,
        marketing_emails: profileData.notification_preferences?.marketing_emails ?? false
      });
      
      setPrivacySettings({
        profile_visibility: profileData.privacy_settings?.profile_visibility || "private",
        show_email: profileData.privacy_settings?.show_email ?? false,
        show_phone: profileData.privacy_settings?.show_phone ?? false,
        show_location: profileData.privacy_settings?.show_location ?? true,
        allow_recruiter_contact: profileData.privacy_settings?.allow_recruiter_contact ?? true
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to fetch profile",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  }, []);

  // Initial load
  useEffect(() => {
    fetchProfile();
  }, [fetchProfile]);

  // Handle form input changes
  const handleInputChange = (field: keyof ProfileUpdateRequest, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  // Handle profile save
  const handleSaveProfile = async () => {
    if (!profile) return;
    
    try {
      setSaving(true);
      
      // Validate URLs
      const updateData = {
        ...formData,
        linkedin_url: formData.linkedin_url ? validateProfileUrl(formData.linkedin_url) : "",
        github_url: formData.github_url ? validateProfileUrl(formData.github_url) : "",
        portfolio_url: formData.portfolio_url ? validateProfileUrl(formData.portfolio_url) : ""
      };
      
      const updatedProfile = await updateProfile(updateData);
      setProfile(updatedProfile);
      setEditMode(false);
      
      toast({
        title: "Success",
        description: "Profile updated successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to update profile",
        variant: "destructive"
      });
    } finally {
      setSaving(false);
    }
  };

  // Handle avatar upload
  const handleAvatarUpload = async (file: File) => {
    const validation = validateAvatarFile(file);
    if (!validation.valid) {
      toast({
        title: "Invalid File",
        description: validation.error,
        variant: "destructive"
      });
      return;
    }

    try {
      setUploading(true);
      setUploadProgress(0);
      
      await uploadAvatar(file, (progress) => {
        setUploadProgress(progress);
      });
      
      await fetchProfile(); // Refresh profile data
      setShowAvatarDialog(false);
      
      toast({
        title: "Success",
        description: "Avatar uploaded successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to upload avatar",
        variant: "destructive"
      });
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  // Handle avatar delete
  const handleDeleteAvatar = async () => {
    try {
      await deleteAvatar();
      await fetchProfile(); // Refresh profile data
      
      toast({
        title: "Success",
        description: "Avatar deleted successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to delete avatar",
        variant: "destructive"
      });
    }
  };

  // Handle file drop
  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    
    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
      handleAvatarUpload(files[0]);
    }
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  // Handle skills management
  const addSkill = () => {
    if (newSkill.trim() && !jobPreferences.skills?.includes(newSkill.trim())) {
      setJobPreferences(prev => ({
        ...prev,
        skills: [...(prev.skills || []), newSkill.trim()]
      }));
      setNewSkill("");
    }
  };

  const removeSkill = (skill: string) => {
    setJobPreferences(prev => ({
      ...prev,
      skills: prev.skills?.filter(s => s !== skill) || []
    }));
  };

  // Handle locations management
  const addLocation = () => {
    if (newLocation.trim() && !jobPreferences.preferred_locations?.includes(newLocation.trim())) {
      setJobPreferences(prev => ({
        ...prev,
        preferred_locations: [...(prev.preferred_locations || []), newLocation.trim()]
      }));
      setNewLocation("");
    }
  };

  const removeLocation = (location: string) => {
    setJobPreferences(prev => ({
      ...prev,
      preferred_locations: prev.preferred_locations?.filter(l => l !== location) || []
    }));
  };

  // Handle job preferences save
  const handleSaveJobPreferences = async () => {
    try {
      setSaving(true);
      
      await updateJobPreferences(jobPreferences);
      await fetchProfile(); // Refresh profile data
      
      toast({
        title: "Success",
        description: "Job preferences updated successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to update job preferences",
        variant: "destructive"
      });
    } finally {
      setSaving(false);
    }
  };

  // Handle notification preferences save
  const handleSaveNotificationPrefs = async () => {
    try {
      setSaving(true);
      
      await updateNotificationPreferences(notificationPrefs);
      
      toast({
        title: "Success",
        description: "Notification preferences updated successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to update notification preferences",
        variant: "destructive"
      });
    } finally {
      setSaving(false);
    }
  };

  // Handle privacy settings save
  const handleSavePrivacySettings = async () => {
    try {
      setSaving(true);
      
      await updatePrivacySettings(privacySettings);
      
      toast({
        title: "Success",
        description: "Privacy settings updated successfully"
      });
      
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to update privacy settings",
        variant: "destructive"
      });
    } finally {
      setSaving(false);
    }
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

  if (!profile) {
    return (
      <PageWrapper>
        <div className="container mx-auto px-4 py-8">
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Failed to load profile information. Please refresh the page and try again.
            </AlertDescription>
          </Alert>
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
            <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
              <User className="h-8 w-8 text-primary" />
              My Profile
            </h1>
            <p className="text-muted-foreground">
              Manage your personal information and preferences
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => fetchProfile()}
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Refresh
            </Button>
          </div>
        </div>

        {/* Profile Completion Card */}
        <Card className="border-l-4 border-l-primary">
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-semibold text-lg">Profile Completion</h3>
                <p className="text-sm text-muted-foreground">
                  Complete your profile to improve job matching
                </p>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold">
                  {profile.profile_completion_percentage}%
                </div>
                <div className="text-xs text-muted-foreground">
                  {profile.profile_completed ? "Complete" : "In Progress"}
                </div>
              </div>
            </div>
            
            <Progress 
              value={profile.profile_completion_percentage} 
              className="mb-4"
              style={{ 
                background: getCompletionColor(profile.profile_completion_percentage) 
              }}
            />
            
            {!profile.profile_completed && (
              <div className="space-y-2">
                <p className="text-sm font-medium">Suggestions to improve your profile:</p>
                <div className="flex flex-wrap gap-2">
                  {getProfileSuggestions(profile).map((suggestion, index) => (
                    <Badge key={index} variant="outline">
                      {suggestion}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Main Profile Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Avatar and Basic Info */}
          <div className="space-y-6">
            {/* Avatar Card */}
            <Card>
              <CardContent className="p-6 text-center">
                <div className="relative inline-block mb-4">
                  {profile.avatar_url ? (
                    <img
                      src={getAvatarUrl(profile, 150)}
                      alt="Profile Avatar"
                      className="w-32 h-32 rounded-full mx-auto object-cover border-4 border-background shadow-lg"
                    />
                  ) : (
                    <div className="w-32 h-32 rounded-full mx-auto bg-primary/10 flex items-center justify-center border-4 border-background shadow-lg">
                      <span className="text-2xl font-bold text-primary">
                        {getUserInitials(profile)}
                      </span>
                    </div>
                  )}
                  
                  <Button
                    size="sm"
                    className="absolute bottom-0 right-0 rounded-full w-8 h-8 p-0"
                    onClick={() => setShowAvatarDialog(true)}
                  >
                    <Camera className="h-4 w-4" />
                  </Button>
                </div>
                
                <h2 className="text-xl font-bold">{profile.get_display_name()}</h2>
                <p className="text-muted-foreground">{profile.email}</p>
                
                {profile.current_position && (
                  <p className="text-sm mt-2">
                    {profile.current_position}
                    {profile.current_company && ` at ${profile.current_company}`}
                  </p>
                )}
              </CardContent>
            </Card>

            {/* Quick Stats */}
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Quick Stats</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-3">
                  <Award className="h-5 w-5 text-orange-500" />
                  <div>
                    <p className="text-sm text-muted-foreground">Experience</p>
                    <p className="font-medium">{formatExperience(profile.years_of_experience)}</p>
                  </div>
                </div>
                
                <div className="flex items-center gap-3">
                  <GraduationCap className="h-5 w-5 text-blue-500" />
                  <div>
                    <p className="text-sm text-muted-foreground">Education</p>
                    <p className="font-medium">{getEducationDisplayName(profile.education_level)}</p>
                  </div>
                </div>
                
                <div className="flex items-center gap-3">
                  <Target className="h-5 w-5 text-green-500" />
                  <div>
                    <p className="text-sm text-muted-foreground">Skills</p>
                    <p className="font-medium">{profile.skills.length} skills listed</p>
                  </div>
                </div>
                
                <div className="flex items-center gap-3">
                  <MapPin className="h-5 w-5 text-purple-500" />
                  <div>
                    <p className="text-sm text-muted-foreground">Locations</p>
                    <p className="font-medium">{profile.preferred_locations.length} preferred</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Profile Details */}
          <div className="lg:col-span-2">
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList className="grid w-full grid-cols-4">
                <TabsTrigger value="personal">Personal</TabsTrigger>
                <TabsTrigger value="preferences">Job Preferences</TabsTrigger>
                <TabsTrigger value="notifications">Notifications</TabsTrigger>
                <TabsTrigger value="privacy">Privacy</TabsTrigger>
              </TabsList>

              {/* Personal Information Tab */}
              <TabsContent value="personal" className="space-y-6">
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>Personal Information</CardTitle>
                        <CardDescription>
                          Update your personal and professional details
                        </CardDescription>
                      </div>
                      <Button
                        variant={editMode ? "default" : "outline"}
                        onClick={() => setEditMode(!editMode)}
                      >
                        {editMode ? (
                          <>
                            <X className="mr-2 h-4 w-4" />
                            Cancel
                          </>
                        ) : (
                          <>
                            <Edit3 className="mr-2 h-4 w-4" />
                            Edit
                          </>
                        )}
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="first_name">First Name</Label>
                        <Input
                          id="first_name"
                          value={formData.first_name || ""}
                          onChange={(e) => handleInputChange("first_name", e.target.value)}
                          disabled={!editMode}
                        />
                      </div>
                      <div>
                        <Label htmlFor="last_name">Last Name</Label>
                        <Input
                          id="last_name"
                          value={formData.last_name || ""}
                          onChange={(e) => handleInputChange("last_name", e.target.value)}
                          disabled={!editMode}
                        />
                      </div>
                    </div>

                    <div>
                      <Label htmlFor="display_name">Display Name</Label>
                      <Input
                        id="display_name"
                        value={formData.display_name || ""}
                        onChange={(e) => handleInputChange("display_name", e.target.value)}
                        disabled={!editMode}
                        placeholder="How you'd like to be addressed"
                      />
                    </div>

                    <div>
                      <Label htmlFor="bio">Professional Bio</Label>
                      <Textarea
                        id="bio"
                        value={formData.bio || ""}
                        onChange={(e) => handleInputChange("bio", e.target.value)}
                        disabled={!editMode}
                        placeholder="Tell us about yourself and your professional background..."
                        className="min-h-[100px]"
                      />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="current_position">Current Position</Label>
                        <Input
                          id="current_position"
                          value={formData.current_position || ""}
                          onChange={(e) => handleInputChange("current_position", e.target.value)}
                          disabled={!editMode}
                          placeholder="e.g. Software Engineer"
                        />
                      </div>
                      <div>
                        <Label htmlFor="current_company">Current Company</Label>
                        <Input
                          id="current_company"
                          value={formData.current_company || ""}
                          onChange={(e) => handleInputChange("current_company", e.target.value)}
                          disabled={!editMode}
                          placeholder="e.g. Tech Corp"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="years_of_experience">Years of Experience</Label>
                        <Input
                          id="years_of_experience"
                          type="number"
                          min="0"
                          max="50"
                          value={formData.years_of_experience || ""}
                          onChange={(e) => handleInputChange("years_of_experience", parseInt(e.target.value) || 0)}
                          disabled={!editMode}
                        />
                      </div>
                      <div>
                        <Label htmlFor="education_level">Education Level</Label>
                        <Select
                          value={formData.education_level || ""}
                          onValueChange={(value) => handleInputChange("education_level", value)}
                          disabled={!editMode}
                        >
                          <SelectTrigger>
                            <SelectValue placeholder="Select education level" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="high_school">High School</SelectItem>
                            <SelectItem value="associate">Associate Degree</SelectItem>
                            <SelectItem value="bachelor">Bachelor's Degree</SelectItem>
                            <SelectItem value="master">Master's Degree</SelectItem>
                            <SelectItem value="phd">PhD</SelectItem>
                            <SelectItem value="other">Other</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                    </div>

                    <div>
                      <Label htmlFor="phone_number">Phone Number</Label>
                      <Input
                        id="phone_number"
                        value={formData.phone_number || ""}
                        onChange={(e) => handleInputChange("phone_number", e.target.value)}
                        disabled={!editMode}
                        placeholder="+1 (555) 123-4567"
                      />
                    </div>

                    <div className="space-y-4">
                      <h4 className="font-semibold">Links & Social</h4>
                      
                      <div className="space-y-3">
                        <div>
                          <Label htmlFor="linkedin_url">
                            <Linkedin className="h-4 w-4 inline mr-2" />
                            LinkedIn Profile
                          </Label>
                          <Input
                            id="linkedin_url"
                            value={formData.linkedin_url || ""}
                            onChange={(e) => handleInputChange("linkedin_url", e.target.value)}
                            disabled={!editMode}
                            placeholder="https://linkedin.com/in/yourprofile"
                          />
                        </div>
                        
                        <div>
                          <Label htmlFor="github_url">
                            <Github className="h-4 w-4 inline mr-2" />
                            GitHub Profile
                          </Label>
                          <Input
                            id="github_url"
                            value={formData.github_url || ""}
                            onChange={(e) => handleInputChange("github_url", e.target.value)}
                            disabled={!editMode}
                            placeholder="https://github.com/yourusername"
                          />
                        </div>
                        
                        <div>
                          <Label htmlFor="portfolio_url">
                            <Globe className="h-4 w-4 inline mr-2" />
                            Portfolio/Website
                          </Label>
                          <Input
                            id="portfolio_url"
                            value={formData.portfolio_url || ""}
                            onChange={(e) => handleInputChange("portfolio_url", e.target.value)}
                            disabled={!editMode}
                            placeholder="https://yourportfolio.com"
                          />
                        </div>
                      </div>
                    </div>

                    {editMode && (
                      <div className="flex justify-end">
                        <Button onClick={handleSaveProfile} disabled={saving}>
                          {saving ? (
                            <>
                              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                              Saving...
                            </>
                          ) : (
                            <>
                              <Save className="mr-2 h-4 w-4" />
                              Save Changes
                            </>
                          )}
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Job Preferences Tab */}
              <TabsContent value="preferences" className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Job Search Preferences</CardTitle>
                    <CardDescription>
                      Configure your job search criteria and preferences
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    {/* Skills */}
                    <div>
                      <Label>Skills</Label>
                      <div className="flex gap-2 mt-2 mb-3">
                        <Input
                          value={newSkill}
                          onChange={(e) => setNewSkill(e.target.value)}
                          placeholder="Add a skill..."
                          onKeyPress={(e) => e.key === "Enter" && addSkill()}
                        />
                        <Button onClick={addSkill} size="sm">
                          <Plus className="h-4 w-4" />
                        </Button>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {jobPreferences.skills?.map((skill, index) => (
                          <Badge key={index} variant="secondary" className="flex items-center gap-1">
                            {skill}
                            <button
                              onClick={() => removeSkill(skill)}
                              className="ml-1 hover:text-destructive"
                            >
                              <X className="h-3 w-3" />
                            </button>
                          </Badge>
                        ))}
                      </div>
                    </div>

                    {/* Preferred Locations */}
                    <div>
                      <Label>Preferred Locations</Label>
                      <div className="flex gap-2 mt-2 mb-3">
                        <Input
                          value={newLocation}
                          onChange={(e) => setNewLocation(e.target.value)}
                          placeholder="Add a location..."
                          onKeyPress={(e) => e.key === "Enter" && addLocation()}
                        />
                        <Button onClick={addLocation} size="sm">
                          <Plus className="h-4 w-4" />
                        </Button>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {jobPreferences.preferred_locations?.map((location, index) => (
                          <Badge key={index} variant="secondary" className="flex items-center gap-1">
                            <MapPin className="h-3 w-3" />
                            {location}
                            <button
                              onClick={() => removeLocation(location)}
                              className="ml-1 hover:text-destructive"
                            >
                              <X className="h-3 w-3" />
                            </button>
                          </Badge>
                        ))}
                      </div>
                    </div>

                    {/* Job Types */}
                    <div>
                      <Label>Preferred Job Types</Label>
                      <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mt-2">
                        {["Full-time", "Part-time", "Contract", "Freelance", "Internship", "Remote"].map((type) => (
                          <label key={type} className="flex items-center space-x-2">
                            <input
                              type="checkbox"
                              checked={jobPreferences.preferred_job_types?.includes(type) || false}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  setJobPreferences(prev => ({
                                    ...prev,
                                    preferred_job_types: [...(prev.preferred_job_types || []), type]
                                  }));
                                } else {
                                  setJobPreferences(prev => ({
                                    ...prev,
                                    preferred_job_types: prev.preferred_job_types?.filter(t => t !== type) || []
                                  }));
                                }
                              }}
                              className="rounded"
                            />
                            <span className="text-sm">{type}</span>
                          </label>
                        ))}
                      </div>
                    </div>

                    <div className="flex justify-end">
                      <Button onClick={handleSaveJobPreferences} disabled={saving}>
                        {saving ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Saving...
                          </>
                        ) : (
                          <>
                            <Save className="mr-2 h-4 w-4" />
                            Save Preferences
                          </>
                        )}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Notifications Tab */}
              <TabsContent value="notifications" className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Notification Preferences</CardTitle>
                    <CardDescription>
                      Configure how you want to receive notifications
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    <div className="space-y-4">
                      {Object.entries(notificationPrefs).map(([key, value]) => (
                        <div key={key} className="flex items-center justify-between">
                          <div>
                            <Label className="font-medium">
                              {key.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}
                            </Label>
                            <p className="text-sm text-muted-foreground">
                              {getNotificationDescription(key)}
                            </p>
                          </div>
                          <Switch
                            checked={value}
                            onCheckedChange={(checked) => 
                              setNotificationPrefs(prev => ({ ...prev, [key]: checked }))
                            }
                          />
                        </div>
                      ))}
                    </div>

                    <div className="flex justify-end">
                      <Button onClick={handleSaveNotificationPrefs} disabled={saving}>
                        {saving ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Saving...
                          </>
                        ) : (
                          <>
                            <Save className="mr-2 h-4 w-4" />
                            Save Preferences
                          </>
                        )}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Privacy Tab */}
              <TabsContent value="privacy" className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Privacy Settings</CardTitle>
                    <CardDescription>
                      Control your profile visibility and data sharing
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    <div>
                      <Label>Profile Visibility</Label>
                      <Select
                        value={privacySettings.profile_visibility}
                        onValueChange={(value: any) => 
                          setPrivacySettings(prev => ({ ...prev, profile_visibility: value }))
                        }
                      >
                        <SelectTrigger className="mt-2">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="public">Public - Visible to everyone</SelectItem>
                          <SelectItem value="contacts">Contacts - Visible to connections</SelectItem>
                          <SelectItem value="private">Private - Only visible to you</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-4">
                      <h4 className="font-medium">Information Visibility</h4>
                      
                      {[
                        { key: "show_email", label: "Show Email Address", icon: Mail },
                        { key: "show_phone", label: "Show Phone Number", icon: Phone },
                        { key: "show_location", label: "Show Location", icon: MapPin },
                        { key: "allow_recruiter_contact", label: "Allow Recruiter Contact", icon: Briefcase }
                      ].map(({ key, label, icon: Icon }) => (
                        <div key={key} className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <Icon className="h-4 w-4 text-muted-foreground" />
                            <Label>{label}</Label>
                          </div>
                          <Switch
                            checked={privacySettings[key as keyof PrivacySettings] as boolean}
                            onCheckedChange={(checked) => 
                              setPrivacySettings(prev => ({ ...prev, [key]: checked }))
                            }
                          />
                        </div>
                      ))}
                    </div>

                    <div className="flex justify-end">
                      <Button onClick={handleSavePrivacySettings} disabled={saving}>
                        {saving ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Saving...
                          </>
                        ) : (
                          <>
                            <Save className="mr-2 h-4 w-4" />
                            Save Settings
                          </>
                        )}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>
        </div>

        {/* Avatar Upload Dialog */}
        <Dialog open={showAvatarDialog} onOpenChange={setShowAvatarDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Update Profile Picture</DialogTitle>
              <DialogDescription>
                Upload a new profile picture or remove your current one
              </DialogDescription>
            </DialogHeader>
            
            <div className="space-y-4">
              {/* Drop Zone */}
              <div
                ref={dropZoneRef}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                className={cn(
                  "border-2 border-dashed rounded-lg p-8 text-center transition-colors",
                  dragOver ? "border-primary bg-primary/5" : "border-muted-foreground/25"
                )}
              >
                {uploading ? (
                  <div className="space-y-4">
                    <Loader2 className="h-8 w-8 animate-spin mx-auto" />
                    <div>
                      <p className="text-sm">Uploading avatar...</p>
                      <Progress value={uploadProgress} className="mt-2" />
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <Upload className="h-8 w-8 mx-auto text-muted-foreground" />
                    <div>
                      <p className="text-sm font-medium">Drop your image here, or click to browse</p>
                      <p className="text-xs text-muted-foreground">
                        Supports JPEG, PNG, WebP up to 5MB
                      </p>
                    </div>
                    <Button
                      variant="outline"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      Choose File
                    </Button>
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="image/*"
                      onChange={(e) => e.target.files?.[0] && handleAvatarUpload(e.target.files[0])}
                      className="hidden"
                    />
                  </div>
                )}
              </div>
            </div>
            
            <DialogFooter>
              {profile.avatar_url && (
                <Button variant="destructive" onClick={handleDeleteAvatar}>
                  <Trash2 className="mr-2 h-4 w-4" />
                  Remove Avatar
                </Button>
              )}
              <Button variant="outline" onClick={() => setShowAvatarDialog(false)}>
                Cancel
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </PageWrapper>
  );
};

// Helper function for notification descriptions
const getNotificationDescription = (key: string): string => {
  const descriptions: Record<string, string> = {
    email_notifications: "Receive notifications via email",
    browser_notifications: "Show browser push notifications",
    scheduler_notifications: "Get notified about scheduler activities",
    application_notifications: "Receive updates about job applications",
    job_match_notifications: "Get notified about new job matches",
    marketing_emails: "Receive promotional emails and newsletters"
  };
  
  return descriptions[key] || "";
};

export default Profile; 