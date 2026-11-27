theory testResult_VC39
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
	and st5_condition_49:"(\<not> ((getVarBool st5 ''buttons_3'') = True))"
	and st5_state:"getPstate st5 ''HeaterController''=''maintaining''"
	and st5_condition_55:"(\<not> ((getVarBool st5 ''boilingButton_0'') = True))"
	and st5_condition_57:"(\<not> ((getVarInt st5 ''temperature_0'') \<ge> (getVarInt st5 ''selectedTemp_0'')))"
	and st5_condition_58:"((getVarInt st5 ''temperature_0'') < ((getVarInt st5 ''selectedTemp_0'') - 5))"
	and st6:"st6=(setVarBool st5 ''heater_0'' True)"
	and st7:"st7=toEnv st6"
	and st_final:"st_final=st7"
shows "inv(st_final)"
end