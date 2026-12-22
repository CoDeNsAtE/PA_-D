;; PA_-D project .cdsinit — auto-configured for mst002 (172.16.108.251)
;; 1. Prevent modal 'UseNextLicense' dialogs from blocking Virtuoso CIW
envSetVal("license" "VLSL_UseNextLicense"      'string "always")
envSetVal("license" "VLSXL_UseNextLicense"     'string "always")
envSetVal("license" "VSEL_UseNextLicense"      'string "always")
envSetVal("license" "ADEL_UseNextLicense"      'string "always")
envSetVal("license" "ADEXL_UseNextLicense"     'string "always")
envSetVal("license" "VLSAdvOpt_UseNextLicense" 'string "always")
envSetVal("license" "VIVA_UseNextLicense"      'string "always")
envSetVal("license" "ADE_UseNextLicense"       'string "always")
envSetVal("license" "Explorer_UseNextLicense"  'string "always")

;; 2. Auto-load RAMIC virtuoso-bridge daemon in interactive GUI sessions
let((vbSetup)
  vbSetup = "/home/yjs26216899/.virtuoso-bridge/virtuoso_bridge_yjs26216899/pa_ngd/virtuoso_bridge/virtuoso_setup.il"
  when(and(hiGraphicMode() isFile(vbSetup))
    printf("[PA_-D .cdsinit] Loading virtuoso-bridge: %s\n" vbSetup)
    load(vbSetup)
  )
)
