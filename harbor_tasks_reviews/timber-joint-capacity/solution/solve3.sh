#!/bin/bash
set -euo pipefail

# Milestone 3: Report generation with bay summary (report subcommand)

cat > /app/src/report_gen.ads << 'ADAEOF'
package Report_Gen is

   procedure Generate_Report (DB_Path : String; Species_Dir : String;
                              Analysis_Dir : String; Report_Path : String);

end Report_Gen;
ADAEOF

cat > /app/src/report_gen.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Strings.Unbounded;
with Ada.Strings.Fixed;
with JSON_IO;
with DB_Ops;
with Capacity;

package body Report_Gen is

   use Ada.Text_IO;
   use Ada.Strings.Unbounded;

   function Round_3 (V : Long_Float) return Long_Float is
   begin
      return Long_Float'Rounding (V * 1000.0) / 1000.0;
   end Round_3;

   type Report_Entry is record
      Joint_ID           : Unbounded_String;
      Bay_ID             : Unbounded_String;
      Capacity_Ratio     : Long_Float;
      Redistributed_Load : Long_Float;
      Intervention       : Unbounded_String;
      Monitor            : Boolean;
   end record;

   -- Parse comma-separated joint list
   type JID_Array is array (1 .. 20) of Unbounded_String;

   procedure Parse_Joint_List (CSV : String; IDs : out JID_Array; Count : out Natural) is
      Start : Natural := CSV'First;
      Pos   : Natural;
   begin
      Count := 0;
      while Start <= CSV'Last loop
         Pos := Ada.Strings.Fixed.Index (CSV (Start .. CSV'Last), ",");
         Count := Count + 1;
         if Pos = 0 then
            IDs (Count) := To_Unbounded_String (
              Ada.Strings.Fixed.Trim (CSV (Start .. CSV'Last), Ada.Strings.Both));
            return;
         else
            IDs (Count) := To_Unbounded_String (
              Ada.Strings.Fixed.Trim (CSV (Start .. Pos - 1), Ada.Strings.Both));
            Start := Pos + 1;
         end if;
      end loop;
   end Parse_Joint_List;

   procedure Generate_Report (DB_Path : String; Species_Dir : String;
                              Analysis_Dir : String; Report_Path : String) is
      Keys : DB_Ops.Key_Array_Access;
      File : File_Type;

      -- Track bay info for bay_summary
      type Bay_Info is record
         Bay_ID       : Unbounded_String;
         Design_Load  : Long_Float;
         Joints_CSV   : Unbounded_String;
      end record;

      Bay_Infos : array (1 .. 10) of Bay_Info;
      Bay_Count : Natural := 0;

      -- Joint-to-bay mapping
      type JBay_Map is record
         Joint_ID : Unbounded_String;
         Bay_ID   : Unbounded_String;
      end record;
      JBay : array (1 .. 20) of JBay_Map;
      JBay_Count : Natural := 0;

      function Get_Bay_For_Joint (JID : String) return String is
      begin
         for I in 1 .. JBay_Count loop
            if To_String (JBay (I).Joint_ID) = JID then
               return To_String (JBay (I).Bay_ID);
            end if;
         end loop;
         return "";
      end Get_Bay_For_Joint;

   begin
      DB_Ops.Open_DB (DB_Path);
      Keys := DB_Ops.List_Keys;

      -- First pass: collect bay info and build joint-to-bay mapping
      for I in Keys'Range loop
         declare
            K : constant String := To_String (Keys (I));
         begin
            if K'Length >= 4 and then K (K'First .. K'First + 3) = "bay_" then
               declare
                  Bay_Data : constant String := DB_Ops.Get_Record (K);
                  Bay_JSON : constant JSON_IO.JSON_String := To_Unbounded_String (Bay_Data);
                  BID      : constant String := JSON_IO.Get_String (Bay_JSON, "bay_id");
                  DL       : constant Long_Float := JSON_IO.Get_Float (Bay_JSON, "design_load_lbs");
                  JCSV     : constant String := JSON_IO.Get_String (Bay_JSON, "joints");
                  Bay_JIDs : JID_Array;
                  Bay_JCnt : Natural;
               begin
                  Bay_Count := Bay_Count + 1;
                  Bay_Infos (Bay_Count).Bay_ID := To_Unbounded_String (BID);
                  Bay_Infos (Bay_Count).Design_Load := DL;
                  Bay_Infos (Bay_Count).Joints_CSV := To_Unbounded_String (JCSV);

                  Parse_Joint_List (JCSV, Bay_JIDs, Bay_JCnt);
                  for J in 1 .. Bay_JCnt loop
                     JBay_Count := JBay_Count + 1;
                     JBay (JBay_Count).Joint_ID := Bay_JIDs (J);
                     JBay (JBay_Count).Bay_ID := To_Unbounded_String (BID);
                  end loop;
               end;
            end if;
         end;
      end loop;

      -- Build joint entries
      declare
         Entries : array (1 .. 20) of Report_Entry;
         Count   : Natural := 0;
      begin
         for I in Keys'Range loop
            declare
               K : constant String := To_String (Keys (I));
            begin
               -- Skip bay keys
               if K'Length < 4 or else K (K'First .. K'First + 3) /= "bay_" then
                  Count := Count + 1;
                  declare
                     JID   : constant String := K;
                     Data  : constant String := DB_Ops.Get_Record (JID);
                     S     : constant JSON_IO.JSON_String := To_Unbounded_String (Data);
                     R     : constant Capacity.Analysis_Result :=
                       Capacity.Compute_From_Stored (Data, Species_Dir);
                     Decay : constant Long_Float := JSON_IO.Get_Float (S, "decay_depth_in");
                     BW    : constant Long_Float := JSON_IO.Get_Float (S, "beam_width_in");
                     BD    : constant Long_Float := JSON_IO.Get_Float (S, "beam_depth_in");

                     -- Read redistributed load from analysis output
                     Analysis_Path : constant String := Analysis_Dir & "/" & JID & ".json";
                     AJ      : constant JSON_IO.JSON_String := JSON_IO.Read_File (Analysis_Path);
                     Redist  : constant Long_Float := JSON_IO.Get_Float (AJ, "redistributed_load_lbs");

                     Min_Cap : Long_Float;
                     Ratio   : Long_Float;
                     Smaller : Long_Float;
                     Bay_ID_Str : constant String := Get_Bay_For_Joint (JID);
                  begin
                     Min_Cap := Long_Float'Min (R.Shear_Capacity,
                                  Long_Float'Min (R.Bearing_Capacity, R.Peg_Capacity));
                     Ratio := Min_Cap / Redist;

                     Smaller := Long_Float'Min (BW, BD);

                     Entries (Count).Joint_ID := To_Unbounded_String (JID);
                     Entries (Count).Bay_ID := To_Unbounded_String (Bay_ID_Str);
                     Entries (Count).Capacity_Ratio := Ratio;
                     Entries (Count).Redistributed_Load := Redist;
                     Entries (Count).Monitor := Decay > 0.15 * Smaller;

                     if Ratio >= 1.5 then
                        Entries (Count).Intervention := To_Unbounded_String ("adequate");
                     elsif Ratio >= 1.0 then
                        Entries (Count).Intervention := To_Unbounded_String ("sister");
                     elsif Ratio >= 0.6 then
                        Entries (Count).Intervention := To_Unbounded_String ("steel_connector");
                     else
                        Entries (Count).Intervention := To_Unbounded_String ("dutchman_replace");
                     end if;
                  end;
               end if;
            end;
         end loop;

         -- Sort by capacity_ratio ascending (bubble sort)
         declare
            Sorted : Boolean;
            Temp : Report_Entry;
         begin
            loop
               Sorted := True;
               for I in 1 .. Count - 1 loop
                  if Entries (I).Capacity_Ratio > Entries (I + 1).Capacity_Ratio then
                     Temp := Entries (I);
                     Entries (I) := Entries (I + 1);
                     Entries (I + 1) := Temp;
                     Sorted := False;
                  end if;
               end loop;
               exit when Sorted;
            end loop;
         end;

         -- Build joints JSON array
         declare
            Joints_Arr : JSON_IO.JSON_Array_Builder := JSON_IO.Create_Array;
         begin
            for I in 1 .. Count loop
               declare
                  B : JSON_IO.JSON_Builder := JSON_IO.Create;
               begin
                  B.Add ("joint_id", To_String (Entries (I).Joint_ID));
                  B.Add ("bay_id", To_String (Entries (I).Bay_ID));
                  B.Add ("redistributed_load_lbs", Entries (I).Redistributed_Load);
                  B.Add ("capacity_ratio", Round_3 (Entries (I).Capacity_Ratio));
                  B.Add ("intervention", To_String (Entries (I).Intervention));
                  B.Add_Bool ("monitor", Entries (I).Monitor);
                  Joints_Arr.Append (B.To_String);
               end;
            end loop;

            -- Build bay_summary JSON array
            declare
               Bay_Arr : JSON_IO.JSON_Array_Builder := JSON_IO.Create_Array;
            begin
               for B in 1 .. Bay_Count loop
                  declare
                     BB : JSON_IO.JSON_Builder := JSON_IO.Create;
                     Bay_JIDs : JID_Array;
                     Bay_JCnt : Natural;
                     Total_Carried : Long_Float := 0.0;
                     Adequate : Boolean := True;
                  begin
                     Parse_Joint_List (To_String (Bay_Infos (B).Joints_CSV), Bay_JIDs, Bay_JCnt);

                     -- Compute total_carried and adequacy
                     for J in 1 .. Bay_JCnt loop
                        declare
                           JID : constant String := To_String (Bay_JIDs (J));
                           JData : constant String := DB_Ops.Get_Record (JID);
                           JR : constant Capacity.Analysis_Result :=
                             Capacity.Compute_From_Stored (JData, Species_Dir);
                           A_Path : constant String := Analysis_Dir & "/" & JID & ".json";
                           AJ2 : constant JSON_IO.JSON_String := JSON_IO.Read_File (A_Path);
                           Redist2 : constant Long_Float := JSON_IO.Get_Float (AJ2, "redistributed_load_lbs");
                           Min_Cap2 : Long_Float;
                        begin
                           Min_Cap2 := Long_Float'Min (JR.Shear_Capacity,
                                         Long_Float'Min (JR.Bearing_Capacity, JR.Peg_Capacity));
                           Total_Carried := Total_Carried + Long_Float'Min (Min_Cap2, Redist2);
                           if Redist2 > Min_Cap2 then
                              Adequate := False;
                           end if;
                        end;
                     end loop;

                     BB.Add ("bay_id", To_String (Bay_Infos (B).Bay_ID));
                     BB.Add ("design_load_lbs", Bay_Infos (B).Design_Load);
                     BB.Add ("total_carried_lbs", Total_Carried);
                     BB.Add_Bool ("adequate", Adequate);
                     Bay_Arr.Append (BB.To_String);
                  end;
               end loop;

               -- Write final report: {"joints": [...], "bay_summary": [...]}
               Create (File, Out_File, Report_Path);
               Put (File, "{""joints"": ");
               Put (File, Joints_Arr.To_String);
               Put (File, ", ""bay_summary"": ");
               Put (File, Bay_Arr.To_String);
               Put_Line (File, "}");
               Close (File);
            end;
         end;
      end;
      DB_Ops.Close_DB;
   end Generate_Report;

end Report_Gen;
ADAEOF

# Need to expose Compute_From_Stored from Capacity package for report_gen to use
cat > /app/src/capacity.ads << 'ADAEOF'
package Capacity is

   type Analysis_Result is record
      Net_Section_Area : Long_Float;
      Shear_Capacity   : Long_Float;
      Bearing_Capacity : Long_Float;
      Peg_Capacity     : Long_Float;
   end record;

   procedure Analyze_All (DB_Path : String; Species_Dir : String; Output_Dir : String);
   function Compute_From_Stored (Survey_JSON : String; Species_Dir : String) return Analysis_Result;

end Capacity;
ADAEOF

# Update main.adb to include report
cat > /app/src/main.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Command_Line;
with Survey_IO;
with DB_Ops;
with Capacity;
with Report_Gen;

procedure Main is
   use Ada.Text_IO;
   use Ada.Command_Line;

   DB_Path      : constant String := "/app/db/joints.lmdb";
   Survey_Dir   : constant String := "/app/data/surveys";
   Bay_Dir      : constant String := "/app/data/bays";
   Species_Dir  : constant String := "/app/data/species";
   Analysis_Dir : constant String := "/app/output/analysis";
   Report_Path  : constant String := "/app/output/report.json";
begin
   if Argument_Count < 1 then
      Put_Line ("Usage: joint_assess <store|query|list|analyze|report>");
      return;
   end if;

   declare
      Cmd : constant String := Argument (1);
   begin
      if Cmd = "store" then
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Ingest_All_Surveys (Survey_Dir, DB_Path);
         Survey_IO.Ingest_All_Bays (Bay_Dir, DB_Path);
         DB_Ops.Close_DB;
         Put_Line ("Stored all surveys.");
      elsif Cmd = "query" then
         if Argument_Count < 2 then
            Put_Line ("Usage: joint_assess query <joint_id>");
            return;
         end if;
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Print_Record (DB_Path, Argument (2));
         DB_Ops.Close_DB;
      elsif Cmd = "list" then
         DB_Ops.Open_DB (DB_Path);
         Survey_IO.Print_All_IDs (DB_Path);
         DB_Ops.Close_DB;
      elsif Cmd = "analyze" then
         Capacity.Analyze_All (DB_Path, Species_Dir, Analysis_Dir);
      elsif Cmd = "report" then
         Report_Gen.Generate_Report (DB_Path, Species_Dir, Analysis_Dir, Report_Path);
      else
         Put_Line ("Unknown command: " & Cmd);
      end if;
   end;
end Main;
ADAEOF

cd /app/src && gprclean -P joint_assess.gpr 2>&1 || true
cd /app/src && gprbuild -P joint_assess.gpr 2>&1

mkdir -p /app/output/analysis
/app/joint_assess store
/app/joint_assess analyze
/app/joint_assess report
