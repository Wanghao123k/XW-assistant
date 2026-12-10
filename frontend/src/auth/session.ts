export type CurrentUser = { username: string; display_name: string };

export async function fetchCurrentUser(): Promise<CurrentUser | null> {
  const response = await fetch("/api/users/me", {
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (response.status === 401) return null;
  if (!response.ok) throw new Error("无法确认登录状态");

  const user = await response.json();
  if (
    typeof user?.username !== "string" ||
    typeof user?.display_name !== "string"
  ) {
    throw new Error("无法读取登录账号");
  }
  return user;
}

export async function endSession() {
  const response = await fetch("/api/auth/logout", {
    method: "POST",
    signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok && response.status !== 401) throw new Error("退出失败");
}
