theory Requirements
	imports ExtraInvariants
begin
definition req_0 :: "state \<Rightarrow> bool" where
"req_0 s =
(\<forall> sa1. (((toEnvP sa1) \<and> (substate sa1 s)) \<longrightarrow> (\<not> ((theBool (getVarVal sa1 ''out_0'' [])) \<and> (theBool (getVarVal sa1 ''out_1'' []))))))"

definition req_1 :: "state \<Rightarrow> bool" where
"req_1 s =
(\<forall> sa3. (((toEnvP sa3) \<and> (substate sa3 s)) \<longrightarrow> (\<not> ((theBool (getVarVal sa3 ''out_2'' [])) \<and> (theBool (getVarVal sa3 ''out_3'' []))))))"

definition req_2 :: "state \<Rightarrow> bool" where
"req_2 s =
(\<forall> sa5. (((toEnvP sa5) \<and> (substate sa5 s)) \<longrightarrow> ((theBool (getVarVal sa5 ''inp_1'' [])) \<longrightarrow> (\<not> (theBool (getVarVal sa5 ''out_1'' []))))))"

definition req_3 :: "state \<Rightarrow> bool" where
"req_3 s =
(\<forall> sa7. (((toEnvP sa7) \<and> (substate sa7 s)) \<longrightarrow> ((theBool (getVarVal sa7 ''out_2'' [])) \<longrightarrow> ((getPstate sa7 ''Opening'') = ''open''))))"

definition req_4 :: "state \<Rightarrow> bool" where
"req_4 s =
(\<forall> sa11. (((toEnvP sa11) \<and> (substate sa11 s)) \<longrightarrow> (((\<exists> sa9. (((((substate sa9 sa11) \<and> (sa9 \<noteq> sa11)) \<and> (toEnvP sa9)) \<and> (\<forall> sa10. ((((substate sa9 sa10) \<and> (sa9 \<noteq> sa10)) \<and> ((substate sa10 sa11) \<and> (sa10 \<noteq> sa11))) \<longrightarrow> (\<not> (toEnvP sa10))))) \<and> ((getPstate sa9 ''Opening'') = ''open''))) \<and> (theBool (getVarVal sa11 ''inp_1'' []))) \<longrightarrow> ((getPstate sa11 ''Opening'') = ''open''))))"

definition req_5 :: "state \<Rightarrow> bool" where
"req_5 s =
(\<forall> sa13. (((toEnvP sa13) \<and> (substate sa13 s)) \<longrightarrow> ((theBool (getVarVal sa13 ''out_1'' [])) \<longrightarrow> ((getPstate sa13 ''Opening'') = ''closing''))))"

definition req_6 :: "state \<Rightarrow> bool" where
"req_6 s =
(\<forall> sa17. (((toEnvP sa17) \<and> (substate sa17 s)) \<longrightarrow> (((\<exists> sa15. (((((substate sa15 sa17) \<and> (sa15 \<noteq> sa17)) \<and> (toEnvP sa15)) \<and> (\<forall> sa16. ((((substate sa15 sa16) \<and> (sa15 \<noteq> sa16)) \<and> ((substate sa16 sa17) \<and> (sa16 \<noteq> sa17))) \<longrightarrow> (\<not> (toEnvP sa16))))) \<and> ((getPstate sa15 ''Opening'') = ''open''))) \<and> (theBool (getVarVal sa17 ''inp_1'' []))) \<longrightarrow> ((((theBool (getVarVal sa17 ''out_2'' [])) \<and> (\<not> (theBool (getVarVal sa17 ''out_3'' [])))) \<and> (\<not> (theBool (getVarVal sa17 ''out_0'' [])))) \<and> (\<not> (theBool (getVarVal sa17 ''out_1'' [])))))))"

definition req_Opening_opening_0 :: "state \<Rightarrow> bool" where
"req_Opening_opening_0 s =
(\<forall> sa19. ((((toEnvP sa19) \<and> (substate sa19 s)) \<and> ((getPstate sa19 ''Opening'') = ''opening'')) \<longrightarrow> (\<not> (theBool (getVarVal sa19 ''out_1'' [])))))"

definition req_Opening_open_0 :: "state \<Rightarrow> bool" where
"req_Opening_open_0 s =
(\<forall> sa21. ((((toEnvP sa21) \<and> (substate sa21 s)) \<and> ((getPstate sa21 ''Opening'') = ''open'')) \<longrightarrow> ((((\<not> (theBool (getVarVal sa21 ''out_0'' []))) \<and> (\<not> (theBool (getVarVal sa21 ''out_1'' [])))) \<and> (theBool (getVarVal sa21 ''out_2'' []))) \<and> (\<not> (theBool (getVarVal sa21 ''out_3'' []))))))"

definition req_Opening_closing_0 :: "state \<Rightarrow> bool" where
"req_Opening_closing_0 s =
(\<forall> sa23. ((((toEnvP sa23) \<and> (substate sa23 s)) \<and> ((getPstate sa23 ''Opening'') = ''closing'')) \<longrightarrow> (((\<not> (theBool (getVarVal sa23 ''out_0'' []))) \<and> (\<not> (theBool (getVarVal sa23 ''out_2'' [])))) \<and> (theBool (getVarVal sa23 ''out_3'' [])))))"

definition inv where
"inv s =
((constants s)
\<and> (req_0 s)
\<and> (req_1 s)
\<and> (req_2 s)
\<and> (req_3 s)
\<and> (req_4 s)
\<and> (req_5 s)
\<and> (req_6 s)
\<and> (req_Opening_opening_0 s)
\<and> (req_Opening_open_0 s)
\<and> (req_Opening_closing_0 s)
\<and> (extra_states_CarController s)
\<and> (extra_states_Opening s))
"

lemmas inv_defs = inv_def req_0_def req_1_def req_2_def req_3_def req_4_def req_5_def req_6_def req_Opening_opening_0_def req_Opening_open_0_def req_Opening_closing_0_def

end