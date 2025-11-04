import React, { useState } from 'react';
import {
  AutoApplyResponse,
  ApplicationResult,
  ApplicationStatus,
  apiService,
} from '../services/api';
import './AutoApplyButton.css';

const USER_ID = process.env.REACT_APP_USER_ID || 'test_user_123';

interface AutoApplyButtonProps {
  maxApplications?: number;
}

const AutoApplyButton: React.FC<AutoApplyButtonProps> = ({ maxApplications = 10 }) => {
  const [isProcessing, setIsProcessing] = useState(false);
  const [response, setResponse] = useState<AutoApplyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [currentRequestId, setCurrentRequestId] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string>('');
  
  // For checking status by manual input
  const [checkRequestId, setCheckRequestId] = useState<string>('');
  const [isCheckingStatus, setIsCheckingStatus] = useState(false);
  
  // For history view
  const [showHistory, setShowHistory] = useState(false);
  const [history, setHistory] = useState<AutoApplyResponse[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [shouldPoll, setShouldPoll] = useState(false);

  // Poll for status updates of current session
  React.useEffect(() => {
    if (!currentRequestId || !shouldPoll) return;

    const pollStatus = async () => {
      try {
        const status = await apiService.getAutoApplyStatus(currentRequestId);
        
        if (status.status === 'completed' || status.status === 'failed') {
          setResponse(status);
          setShouldPoll(false);
          setStatusMessage('');
        } else {
          setStatusMessage(`Processing... Found ${status.total_jobs_found} jobs, ${status.applications_submitted} applied`);
        }
      } catch (err: any) {
        console.error('Error checking status:', err);
      }
    };

    // Poll every 3 seconds
    const interval = setInterval(pollStatus, 3000);
    pollStatus(); // Initial poll

    return () => clearInterval(interval);
  }, [currentRequestId, shouldPoll]);

  const handleAutoApply = async () => {
    setIsProcessing(true);
    setError(null);
    setResponse(null);
    setCurrentRequestId(null);
    setShouldPoll(false);
    setStatusMessage('Starting auto-apply process...');

    try {
      const result = await apiService.triggerAutoApply({
        user_id: USER_ID,
        max_applications: maxApplications,
      });

      // Immediately show the request_id and start background polling
      setCurrentRequestId(result.request_id);
      setStatusMessage(result.message);
      setIsProcessing(false); // Stop processing state to show request_id immediately
      setShouldPoll(true); // Start background polling for updates
    } catch (err: any) {
      console.error('Auto-apply error:', err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          'An error occurred during auto-apply process'
      );
      setIsProcessing(false);
      setShouldPoll(false);
    }
  };

  const handleCheckStatus = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checkRequestId.trim()) return;

    setIsCheckingStatus(true);
    setError(null);
    setResponse(null);

    try {
      const status = await apiService.getAutoApplyStatus(checkRequestId.trim());
      setResponse(status);
      setCurrentRequestId(checkRequestId.trim());
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          'Failed to fetch status. Please check the Request ID.'
      );
    } finally {
      setIsCheckingStatus(false);
    }
  };

  const loadHistory = async () => {
    setIsLoadingHistory(true);
    setError(null);

    try {
      console.log('Loading history for user:', USER_ID);
      const historyData = await apiService.getUserAutoApplyHistory(USER_ID);
      console.log('History data received:', historyData);
      setHistory(historyData);
      setShowHistory(true);
    } catch (err: any) {
      console.error('Failed to load history:', err);
      setError(
        err.response?.data?.detail ||
          err.message ||
          'Failed to load history'
      );
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const handleHistoryClick = async (requestId: string) => {
    setIsCheckingStatus(true);
    setError(null);
    setResponse(null);
    setShowHistory(false);

    try {
      const status = await apiService.getAutoApplyStatus(requestId);
      setResponse(status);
      setCurrentRequestId(requestId);
      setCheckRequestId(requestId);
    } catch (err: any) {
      setError('Failed to load session details');
    } finally {
      setIsCheckingStatus(false);
    }
  };

  const getStatusColor = (status: ApplicationStatus): string => {
    switch (status) {
      case ApplicationStatus.SUCCESS:
        return '#4CAF50';
      case ApplicationStatus.FAILED:
        return '#f44336';
      case ApplicationStatus.PENDING:
      case ApplicationStatus.PROCESSING:
        return '#FF9800';
      case ApplicationStatus.SKIPPED:
        return '#9E9E9E';
      default:
        return '#9E9E9E';
    }
  };

  const getStatusIcon = (status: ApplicationStatus): string => {
    switch (status) {
      case ApplicationStatus.SUCCESS:
        return '✓';
      case ApplicationStatus.FAILED:
        return '✗';
      case ApplicationStatus.PENDING:
      case ApplicationStatus.PROCESSING:
        return '⟳';
      case ApplicationStatus.SKIPPED:
        return '⊘';
      default:
        return '?';
    }
  };

  return (
    <div className="auto-apply-container">
      <div className="header">
        <h2>🚀 AI Auto-Apply</h2>
        <p className="subtitle">
          Automatically apply to jobs that match your profile using AI
        </p>
      </div>

      {/* Start Auto-Apply Section */}
      <div className="preferences-card">
        <h3>Start New Auto-Apply Session</h3>
        <div className="preferences-grid">
          <div className="preference-item">
            <strong>Max Applications:</strong>
            <span>{maxApplications} per session</span>
          </div>
          <div className="preference-item">
            <strong>Experience Level:</strong>
            <span>Senior, Lead</span>
          </div>
          <div className="preference-item">
            <strong>Max Applications:</strong>
            <span>{maxApplications} per session</span>
          </div>
        </div>
      </div>

      <button
        className={`auto-apply-button ${isProcessing ? 'processing' : ''}`}
        onClick={handleAutoApply}
        disabled={isProcessing}
      >
        {isProcessing ? (
          <>
            <span className="spinner"></span>
            Processing...
          </>
        ) : (
          <>
            <span className="button-icon">🚀</span>
            Start Auto-Apply
          </>
        )}
      </button>

      {/* Show Request ID Immediately */}
      {currentRequestId && (
        <div style={{
          marginTop: '20px',
          padding: '16px',
          backgroundColor: '#e8f5e9',
          borderRadius: '8px',
          border: '2px solid #4caf50'
        }}>
          <h3 style={{ margin: '0 0 8px 0', color: '#2e7d32' }}>
            ✅ Auto-Apply Session Started!
          </h3>
          <div style={{ marginBottom: '8px' }}>
            <strong>Session ID:</strong>
            <div style={{
              marginTop: '4px',
              padding: '8px',
              backgroundColor: '#fff',
              borderRadius: '4px',
              fontFamily: 'monospace',
              fontSize: '14px',
              wordBreak: 'break-all'
            }}>
              {currentRequestId}
            </div>
          </div>
          {statusMessage && (
            <div style={{ marginTop: '8px', color: '#1976d2' }}>
              <strong>Status:</strong> {statusMessage}
            </div>
          )}
          <div style={{ marginTop: '8px', fontSize: '14px', color: '#666' }}>
            💡 Save this ID to check status later
          </div>
        </div>
      )}

      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
        </div>
      )}

      {/* Check Status Form */}
      <div style={{ marginTop: '30px', padding: '20px', backgroundColor: '#f5f5f5', borderRadius: '8px' }}>
        <h3>Check Auto-Apply Session Status</h3>
        <p style={{ fontSize: '14px', color: '#666', marginBottom: '12px' }}>
          Enter a session ID to check the status of any auto-apply session
        </p>
        <form onSubmit={handleCheckStatus} style={{ display: 'flex', gap: '10px' }}>
          <input
            type="text"
            value={checkRequestId}
            onChange={(e) => setCheckRequestId(e.target.value)}
            placeholder="Enter Session ID (e.g., 75c09cbe-412a-4589...)"
            style={{
              flex: 1,
              padding: '10px',
              borderRadius: '4px',
              border: '1px solid #ccc',
              fontSize: '14px'
            }}
          />
          <button
            type="submit"
            disabled={isCheckingStatus || !checkRequestId.trim()}
            style={{
              padding: '10px 20px',
              backgroundColor: '#2196f3',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: 'bold'
            }}
          >
            {isCheckingStatus ? 'Checking...' : 'Check Status'}
          </button>
        </form>
      </div>

      {/* History Button */}
      <div style={{ marginTop: '20px', textAlign: 'center' }}>
        <button
          onClick={loadHistory}
          disabled={isLoadingHistory}
          style={{
            padding: '12px 24px',
            backgroundColor: '#673ab7',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            fontSize: '16px',
            fontWeight: 'bold'
          }}
        >
          {isLoadingHistory ? '📜 Loading...' : '📜 View All Sessions History'}
        </button>
      </div>

      {/* History View */}
      {showHistory && history.length > 0 && (
        <div style={{ marginTop: '30px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3>Auto-Apply Sessions History</h3>
            <button
              onClick={() => setShowHistory(false)}
              style={{
                padding: '6px 12px',
                backgroundColor: '#f44336',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer'
              }}
            >
              Close
            </button>
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{
              width: '100%',
              borderCollapse: 'collapse',
              backgroundColor: 'white',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
            }}>
              <thead>
                <tr style={{ backgroundColor: '#f5f5f5' }}>
                  <th style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #ddd' }}>Date & Time</th>
                  <th style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #ddd' }}>Session ID</th>
                  <th style={{ padding: '12px', textAlign: 'center', borderBottom: '2px solid #ddd' }}>Status</th>
                  <th style={{ padding: '12px', textAlign: 'center', borderBottom: '2px solid #ddd' }}>Jobs Found</th>
                  <th style={{ padding: '12px', textAlign: 'center', borderBottom: '2px solid #ddd' }}>Applied</th>
                  <th style={{ padding: '12px', textAlign: 'center', borderBottom: '2px solid #ddd' }}>Failed</th>
                </tr>
              </thead>
              <tbody>
                {history.map((session) => (
                  <tr
                    key={session.request_id}
                    onClick={() => handleHistoryClick(session.request_id)}
                    style={{
                      cursor: 'pointer',
                      transition: 'background-color 0.2s'
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f5f5f5'}
                    onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'white'}
                  >
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee' }}>
                      {new Date(session.started_at).toLocaleString()}
                    </td>
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee', fontFamily: 'monospace', fontSize: '12px' }}>
                      {session.request_id.substring(0, 20)}...
                    </td>
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee', textAlign: 'center' }}>
                      <span style={{
                        padding: '4px 8px',
                        borderRadius: '4px',
                        fontSize: '12px',
                        fontWeight: 'bold',
                        backgroundColor: session.status === 'completed' ? '#e8f5e9' : session.status === 'processing' ? '#fff3e0' : '#ffebee',
                        color: session.status === 'completed' ? '#2e7d32' : session.status === 'processing' ? '#f57c00' : '#c62828'
                      }}>
                        {session.status.toUpperCase()}
                      </span>
                    </td>
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee', textAlign: 'center' }}>
                      {session.total_jobs_found}
                    </td>
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee', textAlign: 'center', color: '#4caf50', fontWeight: 'bold' }}>
                      {session.applications_submitted}
                    </td>
                    <td style={{ padding: '12px', borderBottom: '1px solid #eee', textAlign: 'center', color: '#f44336', fontWeight: 'bold' }}>
                      {session.applications_failed}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: '12px', fontSize: '14px', color: '#666', fontStyle: 'italic' }}>
            💡 Click on any row to view detailed results
          </div>
        </div>
      )}

      {showHistory && history.length === 0 && !isLoadingHistory && (
        <div style={{ marginTop: '20px', padding: '20px', backgroundColor: '#fff3cd', borderRadius: '8px', border: '1px solid #ffc107' }}>
          <h4 style={{ marginTop: 0, color: '#856404' }}>⚠️ No History Available</h4>
          <p style={{ color: '#856404', marginBottom: '8px' }}>
            History is currently unavailable due to Firebase index requirement.
          </p>
          <p style={{ fontSize: '14px', color: '#856404', marginBottom: '8px' }}>
            To enable history, create the Firebase index by clicking the link in the backend logs, or check status manually using the Session ID.
          </p>
          <p style={{ fontSize: '14px', color: '#856404', marginTop: '16px' }}>
            💡 <strong>Workaround:</strong> Save your Session ID after clicking "Start Auto-Apply" and use the "Check Status" form to track your application.
          </p>
        </div>
      )}

      {response && (
        <div className="results-container">
          <div className="summary-card">
            <h3>Auto-Apply Summary</h3>
            <div className="summary-stats">
              <div className="stat-item">
                <div className="stat-value">{response.total_jobs_found}</div>
                <div className="stat-label">Jobs Found</div>
              </div>
              <div className="stat-item success">
                <div className="stat-value">{response.applications_submitted}</div>
                <div className="stat-label">Successfully Applied</div>
              </div>
              <div className="stat-item failed">
                <div className="stat-value">{response.applications_failed}</div>
                <div className="stat-label">Failed</div>
              </div>
              <div className="stat-item skipped">
                <div className="stat-value">{response.applications_skipped}</div>
                <div className="stat-label">Skipped</div>
              </div>
            </div>
          </div>

          {response.results.length > 0 && (
            <div className="applications-list">
              <h3>Application Results</h3>
              {response.results.map((result: ApplicationResult) => (
                <div key={result.application_id} className="application-card">
                  <div className="application-header">
                    <div className="application-title">
                      <h4>{result.job_title}</h4>
                      <p className="company-name">{result.company}</p>
                    </div>
                    <div
                      className="status-badge"
                      style={{ backgroundColor: getStatusColor(result.status) }}
                    >
                      <span className="status-icon">{getStatusIcon(result.status)}</span>
                      <span className="status-text">{result.status}</span>
                    </div>
                  </div>

                  <div className="application-details">
                    {result.match_score !== undefined && result.match_score !== null && (
                      <div className="detail-item">
                        <strong>Match Score:</strong>
                        <div className="match-score">
                          <div className="match-bar-container">
                            <div
                              className="match-bar"
                              style={{ width: `${result.match_score * 100}%` }}
                            ></div>
                          </div>
                          <span className="match-percentage">
                            {(result.match_score * 100).toFixed(0)}%
                          </span>
                        </div>
                      </div>
                    )}

                    {result.error_message && (
                      <div className="detail-item error-detail" style={{
                        backgroundColor: '#ffebee',
                        padding: '12px',
                        borderRadius: '6px',
                        marginBottom: '8px',
                        border: '1px solid #ef5350'
                      }}>
                        <strong style={{ color: '#c62828' }}>⚠️ Reason for Failure:</strong>
                        <span style={{ color: '#c62828', display: 'block', marginTop: '4px' }}>
                          {result.error_message}
                        </span>
                      </div>
                    )}

                    <div className="detail-item">
                      <strong>Applied At:</strong>
                      <span>{new Date(result.applied_at).toLocaleString()}</span>
                    </div>

                    {result.cover_letter && (
                      <div className="detail-item cover-letter">
                        <strong>Cover Letter Preview:</strong>
                        <p className="cover-letter-text">{result.cover_letter}</p>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default AutoApplyButton;
