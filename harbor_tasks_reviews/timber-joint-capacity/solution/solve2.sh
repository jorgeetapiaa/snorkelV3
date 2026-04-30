#!/bin/bash
set -euo pipefail

# Milestone 2: Capacity computation with bay load redistribution (analyze subcommand)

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

cat > /app/src/capacity.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Strings.Unbounded;
with Ada.Strings.Fixed;
with JSON_IO;
with DB_Ops;

package body Capacity is

   use Ada.Text_IO;
   use Ada.Strings.Unbounded;

   function Load_Species (Species_Dir : String; Species_ID : String) return JSON_IO.JSON_String is
      Path : constant String := Species_Dir & "/" & Species_ID & ".json";
   begin
      return JSON_IO.Read_File (Path);
   end Load_Species;

   function Compute (Survey_JSON : String; Species_Dir : String) return Analysis_Result is
      S : constant JSON_IO.JSON_String := To_Unbounded_String (Survey_JSON);
      Species_ID : constant String := JSON_IO.Get_String (S, "species_id");
      SP : constant JSON_IO.JSON_String := Load_Species (Species_Dir, Species_ID);

      Beam_W   : constant Long_Float := JSON_IO.Get_Float (S, "beam_width_in");
      Beam_D   : constant Long_Float := JSON_IO.Get_Float (S, "beam_depth_in");
      Mort_W   : constant Long_Float := JSON_IO.Get_Float (S, "mortise_width_in");
      Mort_D   : constant Long_Float := JSON_IO.Get_Float (S, "mortise_depth_in");
      Decay_D  : constant Long_Float := JSON_IO.Get_Float (S, "decay_depth_in");
      Decay_ZW : constant Long_Float := JSON_IO.Get_Float (S, "decay_zone_width_in");
      Peg_Dia  : constant Long_Float := JSON_IO.Get_Float (S, "peg_diameter_in");
      Peg_Det  : constant Long_Float := JSON_IO.Get_Float (S, "peg_deterioration_fraction");
      Num_Pegs : constant Long_Float := Long_Float (JSON_IO.Get_Integer (S, "num_pegs"));
      MC       : constant Long_Float := JSON_IO.Get_Float (S, "moisture_content_pct");
      LDF      : constant Long_Float := JSON_IO.Get_Float (S, "load_duration_factor");

      Shear_Allow  : constant Long_Float := JSON_IO.Get_Float (SP, "allowable_shear_psi");
      Bear_Perp    : constant Long_Float := JSON_IO.Get_Float (SP, "allowable_bearing_perp_psi");
      Dowel_Par    : constant Long_Float := JSON_IO.Get_Float (SP, "dowel_bearing_parallel_psi");
      Dowel_Perp   : constant Long_Float := JSON_IO.Get_Float (SP, "dowel_bearing_perp_psi");

      MF : Long_Float;
      Net_Area : Long_Float;
      Relish : Long_Float;
      Shear_Area : Long_Float;
      Shear_Cap : Long_Float;
      Bear_Area : Long_Float;
      Bear_Cap : Long_Float;
      D_Eff : Long_Float;
      Mode_Im : Long_Float;
      Mode_Is : Long_Float;
      Mode_IIIs : Long_Float;
      Peg_Per : Long_Float;
      Peg_Total : Long_Float;
   begin
      if MC > 19.0 then
         MF := 0.8;
      else
         MF := 1.0;
      end if;

      Net_Area := (Beam_W * Beam_D) - (Mort_W * Mort_D) - (Decay_D * Decay_ZW);

      Relish := (Beam_D - Mort_D) / 2.0;
      Shear_Area := 2.0 * Relish * Beam_W;
      Shear_Cap := Shear_Allow * Shear_Area * MF * LDF;

      Bear_Area := Mort_W * Beam_W;
      Bear_Cap := Bear_Perp * Bear_Area * MF * LDF;

      D_Eff := Peg_Dia * (1.0 - Peg_Det);
      Mode_Im := Dowel_Par * D_Eff * Beam_W;
      Mode_Is := Dowel_Perp * D_Eff * Beam_D;
      Mode_IIIs := Mode_Im / (1.0 + Dowel_Par / Dowel_Perp);
      Peg_Per := Long_Float'Min (Mode_Im, Long_Float'Min (Mode_Is, Mode_IIIs));
      Peg_Total := Num_Pegs * Peg_Per * MF * LDF;

      return (Net_Section_Area => Net_Area,
              Shear_Capacity   => Shear_Cap,
              Bearing_Capacity => Bear_Cap,
              Peg_Capacity     => Peg_Total);
   end Compute;

   function Compute_From_Stored (Survey_JSON : String; Species_Dir : String) return Analysis_Result is
   begin
      return Compute (Survey_JSON, Species_Dir);
   end Compute_From_Stored;

   procedure Write_Analysis (Output_Dir : String; Joint_ID : String;
                             R : Analysis_Result; Redist_Load : Long_Float) is
      File : File_Type;
      Path : constant String := Output_Dir & "/" & Joint_ID & ".json";
      B    : JSON_IO.JSON_Builder := JSON_IO.Create;
   begin
      B.Add ("joint_id", Joint_ID);
      B.Add ("net_section_area_sqin", R.Net_Section_Area);
      B.Add ("shear_capacity_lbs", R.Shear_Capacity);
      B.Add ("bearing_capacity_lbs", R.Bearing_Capacity);
      B.Add ("peg_capacity_lbs", R.Peg_Capacity);
      B.Add ("redistributed_load_lbs", Redist_Load);
      Create (File, Out_File, Path);
      Put_Line (File, B.To_String);
      Close (File);
   end Write_Analysis;

   -- Parse comma-separated joint list from bay JSON "joints" field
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

   procedure Analyze_All (DB_Path : String; Species_Dir : String; Output_Dir : String) is
      Keys : DB_Ops.Key_Array_Access;
      -- Max 20 joints
      type Float_Arr is array (1 .. 20) of Long_Float;
      type Bool_Arr is array (1 .. 20) of Boolean;

      Joint_IDs   : array (1 .. 20) of Unbounded_String;
      Net_Areas   : Float_Arr := (others => 0.0);
      Gov_Caps    : Float_Arr := (others => 0.0);
      Results     : array (1 .. 20) of Analysis_Result;
      Joint_Count : Natural := 0;

      -- Bay processing
      Bay_IDs   : array (1 .. 10) of Unbounded_String;
      Bay_Count : Natural := 0;

      -- Per-joint redistributed load
      Redist_Loads : Float_Arr := (others => 0.0);

      function Find_Joint_Index (JID : String) return Natural is
      begin
         for I in 1 .. Joint_Count loop
            if To_String (Joint_IDs (I)) = JID then
               return I;
            end if;
         end loop;
         return 0;
      end Find_Joint_Index;

   begin
      DB_Ops.Open_DB (DB_Path);
      Keys := DB_Ops.List_Keys;

      -- First pass: compute capacity for all joints, collect bay keys
      for I in Keys'Range loop
         declare
            K : constant String := To_String (Keys (I));
         begin
            if K'Length >= 4 and then K (K'First .. K'First + 3) = "bay_" then
               Bay_Count := Bay_Count + 1;
               Bay_IDs (Bay_Count) := Keys (I);
            else
               Joint_Count := Joint_Count + 1;
               declare
                  Data : constant String := DB_Ops.Get_Record (K);
                  R    : constant Analysis_Result := Compute (Data, Species_Dir);
                  Min_Cap : Long_Float;
               begin
                  Joint_IDs (Joint_Count) := Keys (I);
                  Results (Joint_Count) := R;
                  Net_Areas (Joint_Count) := R.Net_Section_Area;
                  Min_Cap := Long_Float'Min (R.Shear_Capacity,
                               Long_Float'Min (R.Bearing_Capacity, R.Peg_Capacity));
                  Gov_Caps (Joint_Count) := Min_Cap;
               end;
            end if;
         end;
      end loop;

      -- Process each bay: distribute load and run iterative yield redistribution
      for B in 1 .. Bay_Count loop
         declare
            Bay_Key  : constant String := To_String (Bay_IDs (B));
            Bay_Data : constant String := DB_Ops.Get_Record (Bay_Key);
            Bay_JSON : constant JSON_IO.JSON_String := To_Unbounded_String (Bay_Data);
            Design_Load : constant Long_Float := JSON_IO.Get_Float (Bay_JSON, "design_load_lbs");
            Joints_CSV  : constant String := JSON_IO.Get_String (Bay_JSON, "joints");

            Bay_JIDs  : JID_Array;
            Bay_JCount : Natural;
            Bay_Indices : array (1 .. 20) of Natural;

            -- Per-bay-joint state
            Demands   : Float_Arr := (others => 0.0);
            Failed    : Bool_Arr := (others => False);
            Total_Net : Long_Float := 0.0;
            Changed   : Boolean;
         begin
            Parse_Joint_List (Joints_CSV, Bay_JIDs, Bay_JCount);

            -- Map bay joints to global indices and compute total net section
            for J in 1 .. Bay_JCount loop
               Bay_Indices (J) := Find_Joint_Index (To_String (Bay_JIDs (J)));
               Total_Net := Total_Net + Net_Areas (Bay_Indices (J));
            end loop;

            -- Initial proportional distribution
            for J in 1 .. Bay_JCount loop
               Demands (J) := Design_Load * Net_Areas (Bay_Indices (J)) / Total_Net;
            end loop;

            -- Iterative yield redistribution
            loop
               Changed := False;
               declare
                  Total_Excess   : Long_Float := 0.0;
                  Unfailed_Net   : Long_Float := 0.0;
               begin
                  -- Find joints where demand > governing capacity
                  for J in 1 .. Bay_JCount loop
                     if not Failed (J) and then Demands (J) > Gov_Caps (Bay_Indices (J)) then
                        Total_Excess := Total_Excess + (Demands (J) - Gov_Caps (Bay_Indices (J)));
                        Failed (J) := True;
                        Changed := True;
                     end if;
                  end loop;

                  exit when not Changed;

                  -- Compute unfailed net section total
                  for J in 1 .. Bay_JCount loop
                     if not Failed (J) then
                        Unfailed_Net := Unfailed_Net + Net_Areas (Bay_Indices (J));
                     end if;
                  end loop;

                  -- Redistribute excess proportionally to unfailed joints
                  if Unfailed_Net > 0.0 then
                     for J in 1 .. Bay_JCount loop
                        if not Failed (J) then
                           Demands (J) := Demands (J) +
                             Total_Excess * Net_Areas (Bay_Indices (J)) / Unfailed_Net;
                        end if;
                     end loop;
                  end if;
               end;
            end loop;

            -- Store final demands as redistributed loads
            for J in 1 .. Bay_JCount loop
               Redist_Loads (Bay_Indices (J)) := Demands (J);
            end loop;
         end;
      end loop;

      -- Write analysis files with redistributed load
      for I in 1 .. Joint_Count loop
         Write_Analysis (Output_Dir, To_String (Joint_IDs (I)),
                         Results (I), Redist_Loads (I));
      end loop;

      DB_Ops.Close_DB;
   end Analyze_All;

end Capacity;
ADAEOF

# Update main.adb to include analyze
cat > /app/src/main.adb << 'ADAEOF'
with Ada.Text_IO;
with Ada.Command_Line;
with Survey_IO;
with DB_Ops;
with Capacity;

procedure Main is
   use Ada.Text_IO;
   use Ada.Command_Line;

   DB_Path     : constant String := "/app/db/joints.lmdb";
   Survey_Dir  : constant String := "/app/data/surveys";
   Bay_Dir     : constant String := "/app/data/bays";
   Species_Dir : constant String := "/app/data/species";
   Output_Dir  : constant String := "/app/output/analysis";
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
         Capacity.Analyze_All (DB_Path, Species_Dir, Output_Dir);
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
