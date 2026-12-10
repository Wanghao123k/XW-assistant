export const legalAssistant = {
  label: "法律助手",
  title: "法律助手小王",
  path: "/",
} as const;

export const vocalCoach = {
  label: "声乐教练",
  title: "声乐教练",
  path: "/vocal-coach",
} as const;

export const workspaceModules = [legalAssistant, vocalCoach] as const;
export type WorkspaceModule = (typeof workspaceModules)[number];

export function moduleForPath(pathname: string): WorkspaceModule {
  try {
    const path = decodeURIComponent(pathname);
    if (path === vocalCoach.path || path === `${vocalCoach.path}/`) {
      return vocalCoach;
    }
  } catch {
    // 无效编码回到默认模块。
  }
  return legalAssistant;
}

export function loginDestination(search: string) {
  const targets = new URLSearchParams(search).getAll("next");
  return targets.length === 1 && targets[0] === vocalCoach.path
    ? vocalCoach.path
    : legalAssistant.path;
}
