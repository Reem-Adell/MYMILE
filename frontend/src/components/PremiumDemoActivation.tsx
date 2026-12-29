// Hackathon demo: activates Premium for the logged-in user without a payment.
// The backend decides everything (POST /subscriptions/activate-demo takes no
// input); the UI shows Premium only after a fresh /auth/me confirms it.
import { useState } from 'react';
import { api, getErrorMessage } from '../services/api';
import { SessionExpiredError } from '../services/payments';

interface Props {
  /** Refresh the user from GET /auth/me; resolves true only if the backend now says Premium. */
  refreshUser: () => Promise<boolean>;
  onActivated: () => void;
  onSessionExpired: () => void;
}

export function PremiumDemoActivation({ refreshUser, onActivated, onSessionExpired }: Props) {
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activate = async () => {
    if (working) return;
    setWorking(true);
    setError(null);
    try {
      await api.activatePremiumDemo();
      if (await refreshUser()) onActivated();
      else setError('Premium could not be confirmed yet. Please try again.');
    } catch (err: any) {
      if (err instanceof SessionExpiredError) return; // refreshUser() already handled it
      if (err?.response?.status === 401) return onSessionExpired();
      setError(getErrorMessage(err, 'Premium could not be activated. Please try again.'));
    } finally {
      setWorking(false);
    }
  };

  return (
    <div className="space-y-2">
      <button className="btn btn-primary full-btn" onClick={activate} disabled={working}>
        {working ? 'Activating…' : 'Activate Premium Demo'}
      </button>
      <p className="text-sm font-semibold text-center">Hackathon Demo – No payment required.</p>
      {error && (
        <div role="alert" className="rounded-xl border p-3 text-xs leading-relaxed bg-red-50 border-red-200 text-red-800">
          {error}
        </div>
      )}
    </div>
  );
}
