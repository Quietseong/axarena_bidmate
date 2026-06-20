import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, Pressable } from "@/tw";
import { C } from "@/theme/tokens";
import type { Draft } from "@/data/mockDraft";

const won = (n: number) => `${n.toLocaleString("ko-KR")}원`;
const career = (m: number) => `${Math.floor(m / 12)}년 ${m % 12}개월`;

export function DraftPreviewCard({ draft }: { draft: Draft }) {
  const { company, personnel, performance, summaryNote, stats } = draft;
  return (
    <View className="flex-1 rounded-xl border border-outline-variant bg-surface-container-low p-1">
      {/* Card header */}
      <View className="flex-row items-center justify-between rounded-t-lg border-b border-outline-variant bg-surface-container-high px-6 py-4">
        <View className="flex-row items-center gap-3">
          <MaterialIcons name="description" size={18} color={C.primary} />
          <Text className="font-geist text-xs font-semibold uppercase text-on-surface">완성본 초안 미리보기</Text>
        </View>
        <View className="flex-row gap-2">
          <Pressable className="p-1">
            <MaterialIcons name="zoom-in" size={18} color={C.onSurfaceVariant} />
          </Pressable>
          <Pressable className="p-1">
            <MaterialIcons name="print" size={18} color={C.onSurfaceVariant} />
          </Pressable>
        </View>
      </View>

      {/* Document body */}
      <View className="m-4 rounded-lg bg-[#1e1e2e] p-10">
        <View className="mx-auto w-full max-w-[640px] gap-6">
          <Text className="mb-6 text-center font-sans text-base font-bold text-on-surface">
            완성본 초안 — {draft.session.taskName}
          </Text>

          {/* 1. 일반현황 */}
          <Text className="font-sans text-sm font-bold text-on-surface">1. 제안사 일반현황</Text>
          <View className="gap-1">
            <Text className="font-sans text-sm leading-relaxed text-on-surface-variant">
              회사명: {company.name}  ·  대표자: {company.ceo}
            </Text>
            <Text className="font-sans text-sm leading-relaxed text-on-surface-variant">
              사업자등록번호: {company.bizRegNo}  ·  상시직원: {company.employees}명
            </Text>
            <Text className="font-sans text-sm leading-relaxed text-on-surface-variant">
              주소: {company.address}
            </Text>
          </View>

          {/* AI 요약 노트 */}
          <View className="rounded-r-lg border-l-4 border-primary bg-surface-container-highest/40 p-5">
            <View className="mb-2 flex-row items-center gap-2">
              <MaterialIcons name="auto-awesome" size={14} color={C.primary} />
              <Text className="font-sans text-sm font-bold text-primary">
                AI 요약 노트{summaryNote.kind === "caution" ? " · [해석 주의]" : ""}
              </Text>
            </View>
            <Text className="font-sans text-sm italic leading-relaxed text-on-surface-variant">
              “{summaryNote.text}”
            </Text>
          </View>

          {/* 2. 참여인력 */}
          <Text className="font-sans text-sm font-bold text-on-surface">
            2. 참여인력 ({personnel.length}명, 경력 {stats.minCareerMonths}개월↑ {stats.careerGeCount}명)
          </Text>
          <View className="gap-1">
            {personnel.map((p) => (
              <Text key={p.name} className="font-sans text-sm leading-relaxed text-on-surface-variant">
                · {p.name}
                {p.isPm ? " ★PM후보" : ""} ({p.position}/{p.dept}, {career(p.careerMonths)}) — {p.rationale}
              </Text>
            ))}
          </View>

          {/* 3. 유사 수행실적 */}
          <Text className="font-sans text-sm font-bold text-on-surface">
            3. 유사 수행실적 ({performance.length}건, 단일 {won(stats.similarMinAmount)}↑)
          </Text>
          <View className="gap-1">
            {performance.map((f) => (
              <Text key={f.taskName} className="font-sans text-sm leading-relaxed text-on-surface-variant">
                · {f.taskName} ({won(f.amount)}, {f.start}~{f.end}, {f.client}) — {f.rationale}
              </Text>
            ))}
          </View>

          {/* 이하 계속 */}
          <View className="h-24 items-center justify-center rounded border-2 border-dashed border-outline-variant/40">
            <Text className="font-geist text-xs text-outline">경영상태·연혁 등 이하 계속…</Text>
          </View>
        </View>
      </View>
    </View>
  );
}
