import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, Pressable } from "@/tw";
import { C } from "@/theme/tokens";

// Upgrade 프로모 카드 재활용 → HITL(담당자 검토 후 1회 승인) 표면화.
// 승인 전엔 HWPX 다운로드 비활성, 승인 시 활성화(게이트).
type Props = { onApprove: () => void; approved: boolean };

export function ApprovalCard({ onApprove, approved }: Props) {
  return (
    <View className="overflow-hidden rounded-xl bg-primary-container p-6">
      {/* 장식용 블러 원 */}
      <View className="absolute -bottom-8 -right-8 h-32 w-32 rounded-full bg-primary opacity-20" />

      <View className="flex-row items-center gap-2">
        <MaterialIcons name={approved ? "verified" : "fact-check"} size={18} color={C.onPrimaryContainer} />
        <Text className="font-sans text-xl font-semibold text-on-primary-container">
          {approved ? "승인 완료" : "검토 후 승인"}
        </Text>
      </View>
      <Text className="mt-2 font-sans text-sm leading-relaxed text-on-primary-container/80">
        {approved
          ? "초안이 승인되었습니다. 상단에서 HWPX를 다운로드하세요. 최종 확정·제출 책임은 담당자에게 있습니다."
          : "담당자 검토가 필요합니다. 초안을 확인한 뒤 승인하면 HWPX 다운로드가 열립니다."}
      </Text>
      <Pressable
        onPress={onApprove}
        disabled={approved}
        className="mt-4 flex-row items-center gap-2 self-start rounded-lg bg-on-primary-container px-4 py-2"
        style={approved ? { opacity: 0.6 } : undefined}
      >
        <MaterialIcons name={approved ? "check-circle" : "check"} size={16} color={C.primaryContainer} />
        <Text className="font-geist text-xs font-bold text-primary-container">
          {approved ? "승인됨" : "초안 승인"}
        </Text>
      </Pressable>
    </View>
  );
}
