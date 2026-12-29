export const legalAssistant = {
  id: "legal-assistant",
  label: "法律助手",
  title: "法律助手小王",
  path: "/",
} as const;

export const vocalCoach = {
  id: "vocal-coach",
  label: "声乐教练",
  title: "声乐教练",
  path: "/vocal-coach",
} as const;

export const yearlyScrapbook = {
  id: "yearly-scrapbook",
  label: "年度手账",
  title: "2026 年度手账",
  path: "/yearly-scrapbook",
} as const;

export const allWorkspaceModules = [
  legalAssistant,
  vocalCoach,
  yearlyScrapbook,
] as const;
export type WorkspaceModule = (typeof allWorkspaceModules)[number];

type UserWithModules = { modules?: readonly string[] } | null | undefined;

export function visibleModulesForUser(
  user: UserWithModules,
): WorkspaceModule[] {
  const allowed = new Set(
    user?.modules?.length ? user.modules : [legalAssistant.id, vocalCoach.id],
  );
  return allWorkspaceModules.filter((module) => allowed.has(module.id));
}

export function canUseModule(
  user: UserWithModules,
  module: WorkspaceModule,
): boolean {
  return visibleModulesForUser(user).includes(module);
}

export function moduleForPath(
  pathname: string,
  user?: UserWithModules,
): WorkspaceModule {
  try {
    const path = decodeURIComponent(pathname);
    if (path === vocalCoach.path || path === `${vocalCoach.path}/`) {
      return vocalCoach;
    }
    if (path === yearlyScrapbook.path || path === `${yearlyScrapbook.path}/`) {
      if (!user || canUseModule(user, yearlyScrapbook)) {
        return yearlyScrapbook;
      }
    }
  } catch {
    // 无效编码回到默认模块。
  }
  return legalAssistant;
}

export function loginDestination(search: string, user?: UserWithModules) {
  const targets = new URLSearchParams(search).getAll("next");
  if (targets.length !== 1) return legalAssistant.path;
  if (targets[0] === vocalCoach.path) return vocalCoach.path;
  if (
    targets[0] === yearlyScrapbook.path &&
    user &&
    canUseModule(user, yearlyScrapbook)
  ) {
    return yearlyScrapbook.path;
  }
  return legalAssistant.path;
}
