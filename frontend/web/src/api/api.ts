import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";
import type {
  AnalysisModuleName,
  AnalysisResponse,
  AppUser,
  BasinData,
  EngineResult,
  NetworkData,
  Scenario,
  ScenarioInput,
  SimulationRun,
  UserRole,
} from "./types";

interface UserResponse {
  user: AppUser;
}

interface ScenarioResponse {
  scenario: Scenario;
}

interface ScenariosResponse {
  scenarios: Scenario[];
}

interface RunsResponse {
  runs: SimulationRun[];
}

interface RunResponse {
  run: SimulationRun;
}

interface Credentials {
  email: string;
  password: string;
}

interface Registration extends Credentials {
  name: string;
}

interface ScenarioDraft {
  name: string;
  description: string;
  inputs: ScenarioInput;
}

export interface AuditActor {
  id?: string;
  _id?: string;
  name: string;
  email: string;
  role: UserRole;
}

export interface AuditEventEntry {
  id?: string;
  _id?: string;
  action: string;
  resourceType: string;
  resourceId: string;
  actor?: AuditActor | null;
  actorId?: AuditActor | string | null;
  createdAt: string;
}

export const SESSION_EXPIRED_EVENT = "hcos:session-expired";

const rawBaseQuery = fetchBaseQuery({
  baseUrl: "/api/v1",
  credentials: "include",
});

/**
 * A 401 from a data query means the server-side session expired. Emit an
 * app-level event so AuthContext can clear Redux state and route to /login,
 * instead of leaving stale screens visible. Login/register themselves (and
 * the initial /auth/me probe) are expected to return 401 and are ignored.
 */
const baseQuery: typeof rawBaseQuery = async (args, api, extraOptions) => {
  const result = await rawBaseQuery(args, api, extraOptions);
  if (result.error?.status === 401) {
    const url = typeof args === "string" ? args : args.url;
    const isAuthAttempt =
      url.startsWith("/auth/login") || url.startsWith("/auth/register");
    if (!isAuthAttempt && url !== "/auth/me") {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    }
  }
  return result;
};

export const api = createApi({
  reducerPath: "api",
  baseQuery,
  tagTypes: ["Auth", "Scenario", "Run", "Admin"],
  endpoints: (builder) => ({
    health: builder.query<
      { status: string; database: string; simulator: string },
      void
    >({
      query: () => "/health",
    }),
    me: builder.query<UserResponse, void>({
      query: () => "/auth/me",
      providesTags: ["Auth"],
    }),
    login: builder.mutation<UserResponse, Credentials>({
      query: (body) => ({ url: "/auth/login", method: "POST", body }),
      invalidatesTags: ["Auth"],
    }),
    register: builder.mutation<UserResponse, Registration>({
      query: (body) => ({ url: "/auth/register", method: "POST", body }),
      invalidatesTags: ["Auth"],
    }),
    logout: builder.mutation<void, void>({
      query: () => ({ url: "/auth/logout", method: "POST" }),
      invalidatesTags: ["Auth"],
    }),
    scenarios: builder.query<ScenariosResponse, void>({
      query: () => "/scenarios",
      providesTags: ["Scenario"],
    }),
    scenario: builder.query<ScenarioResponse, string>({
      query: (id) => `/scenarios/${id}`,
      providesTags: (_result, _error, id) => [{ type: "Scenario", id }],
    }),
    createScenario: builder.mutation<ScenarioResponse, ScenarioDraft>({
      query: (body) => ({ url: "/scenarios", method: "POST", body }),
      invalidatesTags: ["Scenario"],
    }),
    updateScenario: builder.mutation<
      ScenarioResponse,
      { id: string; changes: Partial<ScenarioDraft> }
    >({
      query: ({ id, changes }) => ({
        url: `/scenarios/${id}`,
        method: "PATCH",
        body: changes,
      }),
      invalidatesTags: (_result, _error, { id }) => [
        "Scenario",
        { type: "Scenario", id },
      ],
    }),
    deleteScenario: builder.mutation<void, string>({
      query: (id) => ({ url: `/scenarios/${id}`, method: "DELETE" }),
      invalidatesTags: ["Scenario"],
    }),
    runs: builder.query<RunsResponse, number | void>({
      query: (limit = 20) => `/simulations?limit=${limit}`,
      providesTags: ["Run"],
    }),
    run: builder.query<RunResponse, string>({
      query: (id) => `/simulations/${id}`,
      providesTags: (_result, _error, id) => [{ type: "Run", id }],
    }),
    createRun: builder.mutation<RunResponse, { scenarioId: string }>({
      query: (body) => ({ url: "/simulations", method: "POST", body }),
      invalidatesTags: ["Run"],
    }),
    replay: builder.mutation<
      {
        replay_match: boolean;
        original_output_sha256: string;
        replayed_output_sha256: string;
        result: EngineResult;
      },
      string
    >({
      query: (id) => ({ url: `/simulations/${id}/replay`, method: "POST" }),
    }),
    runAnalysis: builder.mutation<
      AnalysisResponse,
      {
        inputs: ScenarioInput;
        modules: AnalysisModuleName[];
        params?: Record<string, unknown>;
      }
    >({
      query: (body) => ({ url: "/analysis", method: "POST", body }),
    }),
    compareRuns: builder.query<
      {
        base_run_id: string;
        alternative_run_id: string;
        delay_pcu_hours: { base: number; alternative: number; difference: number };
        average_speed_kmh: { base: number; alternative: number; difference: number };
      },
      { base: string; alt: string }
    >({
      query: ({ base, alt }) =>
        `/simulations/compare?base=${encodeURIComponent(base)}&alt=${encodeURIComponent(alt)}`,
    }),
    network: builder.query<NetworkData, void>({
      query: () => "/network",
    }),
    basin: builder.query<BasinData, void>({
      query: () => "/basin",
    }),
    adminUsers: builder.query<{ users: AppUser[] }, void>({
      query: () => "/admin/users",
      providesTags: ["Admin"],
    }),
    setUserRole: builder.mutation<UserResponse, { id: string; role: UserRole }>({
      query: ({ id, role }) => ({
        url: `/admin/users/${id}/role`,
        method: "PATCH",
        body: { role },
      }),
      invalidatesTags: ["Admin"],
    }),
    adminAudit: builder.query<
      { events: AuditEventEntry[]; count?: number; limit?: number },
      number | void
    >({
      query: (limit = 50) => `/admin/audit?limit=${limit}`,
      providesTags: ["Admin"],
    }),
  }),
});

export const {
  useHealthQuery,
  useMeQuery,
  useLoginMutation,
  useRegisterMutation,
  useLogoutMutation,
  useScenariosQuery,
  useScenarioQuery,
  useCreateScenarioMutation,
  useUpdateScenarioMutation,
  useDeleteScenarioMutation,
  useRunsQuery,
  useRunQuery,
  useRunAnalysisMutation,
  useCreateRunMutation,
  useReplayMutation,
  useLazyCompareRunsQuery,
  useNetworkQuery,
  useBasinQuery,
  useAdminUsersQuery,
  useSetUserRoleMutation,
  useAdminAuditQuery,
} = api;
