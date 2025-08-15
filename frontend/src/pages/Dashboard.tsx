import { useEnvironment } from '../hooks/useEnvironment'

export default function Dashboard() {
  const { appName, apiBaseUrl, features } = useEnvironment()

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-gray-900 mb-2">
          Welcome to {appName}
        </h1>
        <p className="text-lg text-gray-600">
          AI-powered job search and application platform
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {/* Resume Analysis Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">Resume Analysis</h3>
          <p className="text-gray-600 mb-4">
            Upload your resume for AI-powered analysis and optimization suggestions.
          </p>
          <button className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors">
            Upload Resume
          </button>
        </div>

        {/* Job Search Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">Job Search</h3>
          <p className="text-gray-600 mb-4">
            Find relevant job opportunities using AI-powered matching.
          </p>
          <button className="w-full bg-green-600 text-white py-2 px-4 rounded-md hover:bg-green-700 transition-colors">
            Search Jobs
          </button>
        </div>

        {/* Cover Letter Generation Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">Cover Letters</h3>
          <p className="text-gray-600 mb-4">
            Generate tailored cover letters for specific job applications.
          </p>
          <button className="w-full bg-purple-600 text-white py-2 px-4 rounded-md hover:bg-purple-700 transition-colors">
            Generate Letter
          </button>
        </div>

        {/* AI Chat Assistant Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">AI Career Coach</h3>
          <p className="text-gray-600 mb-4">
            Chat with your AI career coach for personalized advice.
          </p>
          <button className="w-full bg-orange-600 text-white py-2 px-4 rounded-md hover:bg-orange-700 transition-colors">
            Start Chat
          </button>
        </div>

        {/* Auto-Apply Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">Auto-Apply</h3>
          <p className="text-gray-600 mb-4">
            Automatically apply to relevant jobs with AI automation.
          </p>
          <button className="w-full bg-red-600 text-white py-2 px-4 rounded-md hover:bg-red-700 transition-colors">
            Auto-Apply
          </button>
        </div>

        {/* Insights Card */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold mb-3">Career Insights</h3>
          <p className="text-gray-600 mb-4">
            Get AI-powered insights about your career progression.
          </p>
          <button className="w-full bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 transition-colors">
            View Insights
          </button>
        </div>
      </div>

      {/* Environment Info (Debug) */}
      {features.debug && (
        <div className="mt-8 bg-gray-100 rounded-lg p-4">
          <h4 className="font-semibold mb-2">Environment Information</h4>
          <div className="text-sm text-gray-600 space-y-1">
            <div>API Base URL: {apiBaseUrl}</div>
            <div>Dark Mode: {features.darkMode ? 'Enabled' : 'Disabled'}</div>
            <div>Analytics: {features.analytics ? 'Enabled' : 'Disabled'}</div>
            <div>AI Features: {features.aiFeatures ? 'Enabled' : 'Disabled'}</div>
          </div>
        </div>
      )}
    </div>
  )
} 