import { useState } from "react";
import { ActivityIndicator } from "react-native";
import { MaterialIcons } from "@expo/vector-icons";
import { LinearGradient } from "expo-linear-gradient";
import * as DocumentPicker from "expo-document-picker";

import { View, Text, Pressable } from "@/tw";
import { C } from "@/theme/tokens";
import type { UploadFiles, UploadAsset } from "@/data/api";

type Props = {
  onUpload: (files: UploadFiles) => void;
  onSample: () => void;
  loading: boolean;
};

// 다중 선택 파일을 확장자로 분류: xlsx→db, hwp/hwpx→rfp, pdf(1번째→공고·2번째→서식)
function classify(assets: DocumentPicker.DocumentPickerAsset[]): UploadFiles | string {
  let rfp: UploadAsset | undefined;
  let db: UploadAsset | undefined;
  const pdfs: UploadAsset[] = [];
  for (const a of assets) {
    const asset: UploadAsset = { uri: a.uri, name: a.name, mimeType: a.mimeType, file: a.file };
    const ext = (a.name.split(".").pop() ?? "").toLowerCase();
    if (ext === "xlsx") db = asset;
    else if (ext === "hwp" || ext === "hwpx") rfp = asset;
    else if (ext === "pdf") pdfs.push(asset);
  }
  if (!pdfs[0] || !rfp || !db) {
    return "공고(PDF) · 제안요청서(HWP/HWPX) · 내부 DB(xlsx)를 모두 선택하세요.";
  }
  return { notice: pdfs[0], rfp, db, forms: pdfs[1] };
}

export function UploadBar({ onUpload, onSample, loading }: Props) {
  const [error, setError] = useState<string | null>(null);

  const pick = async () => {
    setError(null);
    const res = await DocumentPicker.getDocumentAsync({ multiple: true, type: "*/*", copyToCacheDirectory: true });
    if (res.canceled) return;
    const r = classify(res.assets);
    if (typeof r === "string") {
      setError(r);
      return;
    }
    onUpload(r);
  };

  return (
    <LinearGradient
      colors={["rgba(15,15,20,0)", "rgba(15,15,20,1)", "rgba(15,15,20,1)"]}
      locations={[0, 0.55, 1]}
      style={{ position: "absolute", bottom: 0, left: 0, width: "100%", paddingHorizontal: 24, paddingBottom: 24, paddingTop: 56 }}
    >
      <View className="mx-auto w-full max-w-[1000px] flex-row items-center gap-6 rounded-2xl border border-outline-variant bg-surface-container-high p-6">
        <View className="flex-1">
          <Text className="font-sans text-xl font-semibold text-on-surface">새 공고 분석을 시작할까요?</Text>
          <Text className="mt-1 font-sans text-sm text-on-surface-variant">
            입찰공고문(PDF)·제안요청서(HWP)·내부 DB(xlsx)를 함께 선택하세요. {error ? "" : "또는 샘플1로 바로 시도."}
          </Text>
          {error ? <Text className="mt-1 font-geist text-xs text-error">{error}</Text> : null}
        </View>
        <View className="flex-row items-center gap-3">
          <Pressable
            onPress={onSample}
            disabled={loading}
            className="flex-row items-center gap-2 rounded-xl border border-outline-variant bg-secondary-container px-6 py-3 hover:bg-outline-variant"
          >
            <MaterialIcons name="science" size={18} color={C.onSecondaryContainer} />
            <Text className="font-geist text-xs text-on-secondary-container">샘플1으로 시도</Text>
          </Pressable>
          <Pressable
            onPress={pick}
            disabled={loading}
            className="flex-row items-center gap-3 rounded-xl bg-primary px-8 py-3"
            style={loading ? { opacity: 0.6 } : undefined}
          >
            {loading ? (
              <ActivityIndicator size="small" color={C.onPrimary} />
            ) : (
              <MaterialIcons name="upload-file" size={18} color={C.onPrimary} />
            )}
            <Text className="font-geist text-xs font-bold text-on-primary">
              {loading ? "분석 중…" : "문서 업로드"}
            </Text>
          </Pressable>
        </View>
      </View>
      <Text className="mt-4 text-center font-geist text-[10px] uppercase tracking-widest text-outline">
        비드메이트 · 검토용 초안 — 최종 확정·제출 책임은 담당자에게 있습니다
      </Text>
    </LinearGradient>
  );
}
