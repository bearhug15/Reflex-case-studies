theory testResult_VC31
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''buttons_1'' buttons_1)"
	and st2:"st2=(setVarInt st1 ''temperature_0'' temperature_0)"
	and st3:"st3=(setVarBool st2 ''buttons_2'' buttons_2)"
	and st4:"st4=(setVarBool st3 ''buttons_3'' buttons_3)"
	and st5:"st5=(setVarBool st4 ''boilingButton_0'' boilingButton_0)"
	and st5_state:"getPstate st5 ''Init''=''stop''"
	and st5_state:"getPstate st5 ''TempSelection''=''tempSelection''"
	and st5_condition_25:"(\<not> ((getVarBool st5 ''buttons_1'') = True))"
	and st5_condition_37:"(\<not> ((getVarBool st5 ''buttons_2'') = True))"
	and st5_condition_38:"((getVarBool st5 ''buttons_3'') = True)"
	and st6:"st6=(setVarInt st5 ''selectedTemp_0'' 60)"
	and st6_state:"getPstate st6 ''HeaterController''=''maintaining''"
	and st6_condition_44:"(\<not> ((getVarBool st6 ''boilingButton_0'') = True))"
	and st6_condition_46:"(\<not> ((getVarInt st6 ''temperature_0'') \<ge> (getVarInt st6 ''selectedTemp_0'')))"
	and st6_condition_47:"((getVarInt st6 ''temperature_0'') < ((getVarInt st6 ''selectedTemp_0'') - 5))"
	and st7:"st7=(setVarBool st6 ''heater_0'' True)"
	and st8:"st8=toEnv st7"
	and st_final:"st_final=st8"
shows "inv(st_final)"
end