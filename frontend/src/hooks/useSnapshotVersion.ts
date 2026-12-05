/**
 * Custom hook to poll snapshot version for auto-refresh.
 *
 * Polls the data sources status endpoint every 5 seconds to detect
 * when new data is loaded. Returns the current snapshot version,
 * which triggers data reloads in components when it changes.
 */

import { useState, useEffect } from 'react';

export function useSnapshotVersion(): number {
  const [version, setVersion] = useState(0);

  useEffect(() => {
    async function checkVersion() {
      try {
        const response = await fetch('/api/data-sources/status', {credentials: 'same-origin'});
        if (response.ok) {
          const status = await response.json();
          if (status.snapshot) {
            setVersion(status.snapshot.version);
          }
        }
      } catch (e) {
        // Silent fail - just keep current version
      }
    }

    checkVersion();
    const interval = setInterval(checkVersion, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, []);

  return version;
}
