#include <jni.h>
#include "xlsxfc/shared_string_codec.h"
#include "xlsxfc/formula_recalc_kernel.h"
#include "xlsxfc/cache_stale_audit.h"
#include <vector>
static xlsxfc::TilePoint jtrace(JNIEnv* e, jobject o) {
  jclass c = e->GetObjectClass(o);
  xlsxfc::TilePoint p;
  p.part_index = e->GetDoubleField(o, e->GetFieldID(c, "part_index", "D"));
  p.cell_weight = e->GetDoubleField(o, e->GetFieldID(c, "cell_weight", "D"));
  return p;
}
extern "C" JNIEXPORT jobject JNICALL Java_xlsxfc_jni_XlsxfcctlNative_ingestXlsxWorkbook(
  JNIEnv* env, jclass, jobjectArray ptArr, jstring workbookLaneId, jobjectArray winArr) {
  std::vector<xlsxfc::TilePoint> pts;
  jsize n = env->GetArrayLength(ptArr);
  for (jsize i = 0; i < n; ++i)
    pts.push_back(jtrace(env, env->GetObjectArrayElement(ptArr, i)));
  std::vector<xlsxfc::ScoringPattern> wins;
  jsize wn = env->GetArrayLength(winArr);
  jclass wc = env->FindClass("xlsxfc/model/ScoringPatternModel");
  for (jsize i = 0; i < wn; ++i) {
    jobject w = env->GetObjectArrayElement(winArr, i);
    xlsxfc::ScoringPattern pw;
    jstring pid = (jstring)env->GetObjectField(w, env->GetFieldID(wc, "toneId", "Ljava/lang/String;"));
    const char* ps = env->GetStringUTFChars(pid, nullptr);
    pw.toneId = ps ? ps : "";
    env->ReleaseStringUTFChars(pid, ps);
    pw.componentClassId = env->GetDoubleField(w, env->GetFieldID(wc, "componentClassId", "D"));
    pw.componentPriority = env->GetDoubleField(w, env->GetFieldID(wc, "componentPriority", "D"));
    wins.push_back(pw);
  }
  const char* tid = env->GetStringUTFChars(workbookLaneId, nullptr);
  xlsxfc::RoundScoreResult r = xlsxfc::ingestXlsxWorkbook(pts, tid ? tid : "", wins);
  env->ReleaseStringUTFChars(workbookLaneId, tid);
  jclass rc = env->FindClass("xlsxfc/model/RoundScoreResultModel");
  jobject out = env->AllocObject(rc);
  jclass pc = env->FindClass("xlsxfc/model/ScoredPatternModel");
  jobjectArray shared_string_manifest = env->NewObjectArray((jsize)r.shared_string_manifest.size(), pc, nullptr);
  for (jsize i = 0; i < (jsize)r.shared_string_manifest.size(); ++i) {
    jobject po = env->AllocObject(pc);
    jstring js = env->NewStringUTF(r.shared_string_manifest[i].toneId.c_str());
    env->SetObjectField(po, env->GetFieldID(pc, "toneId", "Ljava/lang/String;"), js);
    env->SetDoubleField(po, env->GetFieldID(pc, "peakGradNorm", "D"), r.shared_string_manifest[i].peakGradNorm);
    env->SetDoubleField(po, env->GetFieldID(pc, "formula_token", "D"), r.shared_string_manifest[i].formula_token);
    env->SetDoubleField(po, env->GetFieldID(pc, "componentWeightPct", "D"), r.shared_string_manifest[i].componentWeightPct);
    env->SetObjectArrayElement(shared_string_manifest, i, po);
  }
  jstring jtid = env->NewStringUTF(r.workbookLaneId.c_str());
  env->SetObjectField(out, env->GetFieldID(rc, "workbookLaneId", "Ljava/lang/String;"), jtid);
  env->SetObjectField(out, env->GetFieldID(rc, "shared_string_manifest", "[Lxlsxfc/model/ScoredPatternModel;"), shared_string_manifest);
  env->SetDoubleField(out, env->GetFieldID(rc, "totalGarbageCells", "D"), r.totalGarbageCells);
  return out;
}
extern "C" JNIEXPORT jobject JNICALL Java_xlsxfc_jni_XlsxfcctlNative_recalcFormulaChain(
  JNIEnv* env, jclass, jobjectArray ptArr, jdouble toneCount, jint globalPlayerCount) {
  std::vector<xlsxfc::FanPatternPoint> pts;
  jsize n = env->GetArrayLength(ptArr);
  jclass hc = env->FindClass("xlsxfc/model/FanPatternPointModel");
  for (jsize i = 0; i < n; ++i) {
    jobject o = env->GetObjectArrayElement(ptArr, i);
    xlsxfc::FanPatternPoint p;
    p.toneFreqHz = env->GetDoubleField(o, env->GetFieldID(hc, "toneFreqHz", "D"));
    p.toneAmplitude = env->GetDoubleField(o, env->GetFieldID(hc, "toneAmplitude", "D"));
    pts.push_back(p);
  }
  xlsxfc::FanTableResult r = xlsxfc::recalcFormulaChain(pts, toneCount, globalPlayerCount);
  jclass rc = env->FindClass("xlsxfc/model/FanTableResultModel");
  jobject out = env->AllocObject(rc);
  env->SetDoubleField(out, env->GetFieldID(rc, "weightIntercept", "D"), r.weightIntercept);
  env->SetDoubleField(out, env->GetFieldID(rc, "weightSlope", "D"), r.weightSlope);
  env->SetDoubleField(out, env->GetFieldID(rc, "weightCurvature", "D"), r.weightCurvature);
  env->SetDoubleField(out, env->GetFieldID(rc, "toneCount", "D"), r.toneCount);
  env->SetDoubleField(out, env->GetFieldID(rc, "residualSumSquares", "D"), r.residualSumSquares);
  env->SetBooleanField(out, env->GetFieldID(rc, "syncPass", "Z"), r.syncPass ? JNI_TRUE : JNI_FALSE);
  return out;
}
extern "C" JNIEXPORT jobject JNICALL Java_xlsxfc_jni_XlsxfcctlNative_auditFormulaCache(
  JNIEnv* env, jclass, jobjectArray ptArr, jstring workbookLaneId, jdouble l2NormCap,
  jobjectArray winArr, jdouble toleranceUm, jboolean useWindowSpanWidth) {
  std::vector<xlsxfc::TilePoint> pts;
  jsize n = env->GetArrayLength(ptArr);
  for (jsize i = 0; i < n; ++i)
    pts.push_back(jtrace(env, env->GetObjectArrayElement(ptArr, i)));
  std::vector<xlsxfc::ScoringPattern> wins;
  jsize wn = env->GetArrayLength(winArr);
  jclass wc = env->FindClass("xlsxfc/model/ScoringPatternModel");
  for (jsize i = 0; i < wn; ++i) {
    jobject w = env->GetObjectArrayElement(winArr, i);
    xlsxfc::ScoringPattern pw;
    jstring pid = (jstring)env->GetObjectField(w, env->GetFieldID(wc, "toneId", "Ljava/lang/String;"));
    const char* ps = env->GetStringUTFChars(pid, nullptr);
    pw.toneId = ps ? ps : "";
    env->ReleaseStringUTFChars(pid, ps);
    pw.componentClassId = env->GetDoubleField(w, env->GetFieldID(wc, "componentClassId", "D"));
    pw.componentPriority = env->GetDoubleField(w, env->GetFieldID(wc, "componentPriority", "D"));
    wins.push_back(pw);
  }
  const char* tid = env->GetStringUTFChars(workbookLaneId, nullptr);
  xlsxfc::GuessChainAudit r = xlsxfc::auditFormulaCache(
    pts, tid ? tid : "", l2NormCap, wins, toleranceUm, useWindowSpanWidth == JNI_TRUE);
  env->ReleaseStringUTFChars(workbookLaneId, tid);
  jclass rc = env->FindClass("xlsxfc/model/GuessChainAuditModel");
  jobject out = env->AllocObject(rc);
  jstring jtid = env->NewStringUTF(r.workbookLaneId.c_str());
  env->SetObjectField(out, env->GetFieldID(rc, "workbookLaneId", "Ljava/lang/String;"), jtid);
  env->SetDoubleField(out, env->GetFieldID(rc, "l2NormCap", "D"), r.l2NormCap);
  env->SetBooleanField(out, env->GetFieldID(rc, "delayPass", "Z"), r.delayPass ? JNI_TRUE : JNI_FALSE);
  jclass pc = env->FindClass("xlsxfc/model/ParityFrameModel");
  jobjectArray shared_string_manifest = env->NewObjectArray((jsize)r.shared_string_manifest.size(), pc, nullptr);
  for (jsize i = 0; i < (jsize)r.shared_string_manifest.size(); ++i) {
    jobject po = env->AllocObject(pc);
    jstring js = env->NewStringUTF(r.shared_string_manifest[i].toneId.c_str());
    env->SetObjectField(po, env->GetFieldID(pc, "toneId", "Ljava/lang/String;"), js);
    env->SetDoubleField(po, env->GetFieldID(pc, "peakGradNorm", "D"), r.shared_string_manifest[i].peakGradNorm);
    env->SetDoubleField(po, env->GetFieldID(pc, "dropoutSpanDims", "D"), r.shared_string_manifest[i].dropoutSpanDims);
    env->SetDoubleField(po, env->GetFieldID(pc, "dropoutNormResidual", "D"), r.shared_string_manifest[i].dropoutNormResidual);
    env->SetObjectArrayElement(shared_string_manifest, i, po);
  }
  env->SetObjectField(out, env->GetFieldID(rc, "shared_string_manifest", "[Lxlsxfc/model/ParityFrameModel;"), shared_string_manifest);
  return out;
}
