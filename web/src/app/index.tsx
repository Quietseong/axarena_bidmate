import { useState, type ReactNode } from "react";
import { ActivityIndicator } from "react-native";
import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, ScrollView, Pressable } from "@/tw";
import { C } from "@/theme/tokens";
import type { Badge, Draft } from "@/data/mockDraft";
import * as api from "@/data/api";
import { Sidebar } from "@/components/Sidebar";
import { TopAppBar } from "@/components/TopAppBar";
import { DraftPreviewCard } from "@/components/DraftPreviewCard";
import { ReviewFlagsCard } from "@/components/ReviewFlagsCard";
import { MatchStatsCard } from "@/components/MatchStatsCard";
import { ApprovalCard } from "@/components/ApprovalCard";
import { UploadBar } from "@/components/UploadBar";

type Status = "idle" | "analyzing" | "ready" | "error";
type State = { status: Status; draft?: Draft; error?: string };

function StatusBadge({ badge }: { badge: Badge }) {
  if (badge.tone === "primary") {
    return (
      <View className="flex-row items-center gap-1 rounded-full border border-primary/30 bg-primary/10 px-3 py-1">
        <MaterialIcons name="auto-awesome" size={12} color={C.primary} />
        <Text className="font-geist text-xs text-primary">{badge.label}</Text>
      </View>
    );
  }
  if (badge.tone === "neutral") {
    return (
      <View className="rounded-full border border-outline-variant bg-surface-container px-3 py-1">
        <Text className="font-geist text-xs text-on-surface-variant">{badge.label}</Text>
      </View>
    );
  }
  return (
    <View className="flex-row items-center gap-2 rounded-full border border-outline-variant bg-surface-container-highest px-3 py-1">
      <View className="h-2 w-2 rounded-full bg-green-500" />
      <Text className="font-geist text-xs text-on-surface">{badge.label}</Text>
    </View>
  );
}

function CenterPanel({ children }: { children: ReactNode }) {
  return <View className="min-h-[560px] items-center justify-center gap-4">{children}</View>;
}

export default function Dashboard() {
  const [state, setState] = useState<State>({ status: "idle" });
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [approved, setApproved] = useState(false);

  const run = async (fn: () => Promise<Draft>) => {
    setState({ status: "analyzing" });
    setApproved(false);
    setSessionId(undefined);
    try {
      const draft = await fn();
      setSessionId(draft.session.id);
      setState({ status: "ready", draft });
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      const hint = msg.toLowerCase().includes("fetch")
        ? " — 백엔드(:8000)가 실행 중인지 확인하세요."
        : "";
      setState({ status: "error", error: msg + hint });
    }
  };

  const onDownload = async () => {
    if (!sessionId) return;
    try {
      await api.exportHwpx(sessionId);
    } catch (e) {
      setState((s) => ({ ...s, status: "error", error: e instanceof Error ? e.message : String(e) }));
    }
  };

  return (
    <View className="flex-1 flex-row bg-background">
      <Sidebar />

      <View className="relative flex-1">
        <TopAppBar onDownload={onDownload} downloadEnabled={state.status === "ready" && approved} />

        <ScrollView className="flex-1" contentContainerClassName="p-8 pb-40">
          <View className="mx-auto w-full max-w-[1000px] gap-6">
            {state.status === "idle" && (
              <CenterPanel>
                <MaterialIcons name="upload-file" size={40} color={C.outline} />
                <Text className="font-sans text-xl font-semibold text-on-surface">분석할 공고를 올려주세요</Text>
                <Text className="max-w-[440px] text-center font-sans text-sm text-on-surface-variant">
                  하단에서 입찰공고문·제안요청서·내부 DB를 업로드하거나, “샘플1으로 시도”로 바로 실제 분석을 확인할 수 있습니다.
                </Text>
              </CenterPanel>
            )}

            {state.status === "analyzing" && (
              <CenterPanel>
                <ActivityIndicator size="large" color={C.primary} />
                <Text className="font-sans text-xl font-semibold text-on-surface">분석 중…</Text>
                <Text className="font-sans text-sm text-on-surface-variant">
                  규칙 필터 + 실 LLM 매칭 진행 중입니다. 수십 초 걸릴 수 있습니다.
                </Text>
              </CenterPanel>
            )}

            {state.status === "error" && (
              <CenterPanel>
                <MaterialIcons name="error-outline" size={40} color={C.error} />
                <Text className="font-sans text-xl font-semibold text-on-surface">분석에 실패했습니다</Text>
                <Text className="max-w-[520px] text-center font-sans text-sm text-error">{state.error}</Text>
                <Pressable
                  onPress={() => setState({ status: "idle" })}
                  className="mt-2 rounded-lg border border-outline-variant bg-surface-container-highest px-4 py-2 hover:bg-surface-variant"
                >
                  <Text className="font-geist text-xs text-on-surface">다시 시도</Text>
                </Pressable>
              </CenterPanel>
            )}

            {state.status === "ready" && state.draft && (
              <>
                {/* Page header */}
                <View className="flex-row items-end justify-between">
                  <View className="flex-1 pr-4">
                    <Text className="mb-1 font-geist text-xs uppercase tracking-widest text-primary">
                      세션 #{state.draft.session.id}
                    </Text>
                    <Text className="font-sans text-3xl font-bold text-on-surface">
                      분석 프리뷰: {state.draft.session.taskName}
                    </Text>
                  </View>
                  <View className="flex-row gap-2">
                    {state.draft.session.badges.map((b) => (
                      <StatusBadge key={b.label} badge={b} />
                    ))}
                  </View>
                </View>

                {/* Main grid: 8 / 4 */}
                <View className="flex-row gap-6">
                  <View className="flex-[8]">
                    <DraftPreviewCard draft={state.draft} />
                  </View>
                  <View className="flex-[4] gap-6">
                    <ReviewFlagsCard draft={state.draft} />
                    <MatchStatsCard draft={state.draft} />
                    <ApprovalCard onApprove={() => setApproved(true)} approved={approved} />
                  </View>
                </View>
              </>
            )}
          </View>
        </ScrollView>

        <UploadBar
          onUpload={(files) => run(() => api.analyze(files))}
          onSample={() => run(() => api.analyzeSample())}
          loading={state.status === "analyzing"}
        />
      </View>
    </View>
  );
}
