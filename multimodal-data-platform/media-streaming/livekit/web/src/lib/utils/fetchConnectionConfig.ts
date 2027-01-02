interface ConnectionConfig {
  token: string;
  livekitUrl: string;
}

export default async function fetchConnectionConfig(): Promise<ConnectionConfig> {
  const identity = `viewer-${Date.now()}`;
  const response = await fetch(`/token?identity=${identity}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch token: ${response.statusText}`);
  }
  const data = (await response.json()) as { token: string; livekit_url: string };
  return { token: data.token, livekitUrl: data.livekit_url };
}
