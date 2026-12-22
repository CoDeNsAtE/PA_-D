;; Apply UseNextLicense = "always" live in current Virtuoso session
foreach(tier '("VLSL" "VLSXL" "VSEL" "ADEL" "ADEXL" "VLSAdvOpt" "VIVA" "ADE" "Explorer")
  envSetVal("license" strcat(tier "_UseNextLicense") 'string "always")
)
printf("[PA_-D] Applied UseNextLicense=always for all 9 license tiers.\n")
'LICENSE_ENV_OK
