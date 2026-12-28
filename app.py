import os
import unicodedata
import threading
import sys
import shutil
import subprocess
import copy
import json
import base64
import io
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont, ImageOps, ImageChops, ImageFilter

BUILD_VERSION = "1.7"
APP_NAME = f"GoFit // PROTOTYPE 0003 // BUILD {BUILD_VERSION}"
PRESETS = {"16:9": (1600, 900), "9:16": (900, 1600), "1:1": (1200, 1200), "4:5": (1200, 1500)}

class GoFit(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME); self.geometry("1250x800"); self.minsize(1000, 680); self.withdraw()
        self._app_icon_photo=None; self.apply_window_icon(self)
        self._ai_module_state="checking"; self._ai_module_error=None
        self._splash_started=False; self._splash_phase=0
        self._show_startup_splash()
        self.source = None; self.source_original=None; self.source_path=None; self.preview_photo = None; self.font_path = None
        self.rembg_sessions={}; self.isolation_running=False; self.ai_subject_mask=None; self.ai_subject_mask_original=None
        self.mask_repair_undo=[]; self.mask_repair_redo=[]; self._repair_last=None; self._repair_cursor=None
        self.repair_view_zoom=1.0; self.repair_view_pan=[0.0,0.0]; self._repair_pan_last=None; self._repair_space_down=False
        self._repair_preview_job=None; self._repair_stamp_cache={}
        self._help_art_photo=None
        self.bg = "#20242b"; self.target = PRESETS["16:9"]; self.glyph = "O"
        self.save_path = None; self.glyph_favorites=set(); self.background_image=None; self.background_image_path=None; self.bg2="#ff9b8f"; self.gradient_direction=tk.StringVar(value="Vertical")
        self._preview_job = None
        self.undo_stack=[]; self.redo_stack=[]; self._restoring=False; self._last_state=None
        self.dark_mode=tk.BooleanVar(value=True)
        self.mask_layers=[]; self.active_layer=0; self._layer_rendering=False
        self._build(); self.apply_theme()
        self.mask_layers=[self.capture_mask_layer("Mask 01","Add")]
        self.refresh_layer_list(); self.update_edit_status(); self.update_tech_status(); self._last_state=self.capture_state()
        self.bind("<Configure>", self._on_resize)
        self.after_idle(self.apply_default_workspace)
        self.after(40,self._start_ai_module_check)
        self.after(80,self._animate_startup_splash)
        self.bind_all("<Control-z>",self.shortcut_undo); self.bind_all("<Control-y>",self.shortcut_redo)
        self.bind_all("<Control-d>",self.shortcut_duplicate); self.bind_all("<Delete>",self.shortcut_delete)
        for key,dx,dy in [("Left",-1,0),("Right",1,0),("Up",0,-1),("Down",0,1)]:
            self.bind_all(f"<{key}>",lambda e,x=dx,y=dy:self.shortcut_nudge(e,x,y,1)); self.bind_all(f"<Shift-{key}>",lambda e,x=dx,y=dy:self.shortcut_nudge(e,x,y,10))
        self.bind_all("<KeyPress-r>",self.shortcut_reset_mask); self.bind_all("<KeyPress-0>",self.shortcut_reset_image)

    def _build(self):
        self.columnconfigure(1, weight=1); self.columnconfigure(2,weight=0); self.rowconfigure(0, weight=1)
        # Scrollable tool sidebar: keeps lower controls reachable in smaller/windowed layouts.
        sidebar=tk.Frame(self,bd=0,highlightthickness=0); sidebar.grid(row=0,column=0,sticky="ns")
        sidebar.rowconfigure(0,weight=1); sidebar.columnconfigure(0,weight=1)
        self.tool_canvas=tk.Canvas(sidebar,width=350,highlightthickness=0,bd=0)
        tool_scroll=ttk.Scrollbar(sidebar,orient="vertical",command=self.tool_canvas.yview,style="Warm.Vertical.TScrollbar")
        self.tool_canvas.configure(yscrollcommand=tool_scroll.set)
        self.tool_canvas.grid(row=0,column=0,sticky="ns"); tool_scroll.grid(row=0,column=1,sticky="ns")
        panel=ttk.Frame(self.tool_canvas,padding=12)
        self._tool_window=self.tool_canvas.create_window((0,0),window=panel,anchor="nw")
        panel.bind("<Configure>",self._sync_tool_scrollregion)
        self.tool_canvas.bind("<Configure>",self._sync_tool_width)
        self.tool_canvas.bind("<Enter>",lambda e:self.bind_all("<MouseWheel>",self._tool_mousewheel))
        self.tool_canvas.bind("<Leave>",lambda e:self.unbind_all("<MouseWheel>"))
        viewer=ttk.Frame(self,padding=12); viewer.grid(row=0,column=1,sticky="nsew")
        viewer.columnconfigure(0,weight=1); viewer.rowconfigure(0,weight=1); viewer.rowconfigure(1,weight=0)
        self.layers_panel=ttk.Frame(self,padding=10); self.layers_panel.grid(row=0,column=2,sticky="nsew"); layers=self.layers_panel
        layerhead=ttk.Frame(layers); layerhead.pack(fill="x")
        ttk.Label(layerhead,text="MASK LAYERS // マスク",style="Title.TLabel").pack(side="left")
        ttk.Button(layerhead,text="▶",width=3,command=self.toggle_layers_panel).pack(side="right")
        self.layers_collapsed=False
        self.layers_rail=ttk.Frame(self,padding=(3,8)); self.layers_rail.grid(row=0,column=2,sticky="ns"); self.layers_rail.grid_remove()
        self.layers_rail_top=ttk.Frame(self.layers_rail); self.layers_rail_top.pack(fill="x")
        ttk.Button(self.layers_rail_top,text="◀",width=3,command=self.toggle_layers_panel).pack()
        # Equal visual breathing room above and below the rotated heading.
        self.layers_rail_canvas=tk.Canvas(self.layers_rail,width=34,height=250,highlightthickness=0,bd=0)
        self.layers_rail_canvas.pack(fill="both",expand=True,pady=(6,6))
        self.layers_rail_text=self.layers_rail_canvas.create_text(17,180,text="MASK LAYERS //  マスク",font=("Consolas",17,"bold"),angle=90,anchor="center")
        self.layers_rail_canvas.bind("<Configure>",self._center_layers_rail_title)
        self.layer_list=tk.Listbox(layers,width=25,height=18,exportselection=False,activestyle="none")
        self.layer_list.pack(fill="both",expand=True,pady=(8,6)); self.layer_list.bind("<<ListboxSelect>>",self.select_layer); self.layer_list.bind("<Double-1>",self.rename_layer)
        lr1=ttk.Frame(layers); lr1.pack(fill="x")
        ttk.Button(lr1,text="+ NEW",command=self.new_layer).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(lr1,text="DUPLICATE",command=self.duplicate_layer).pack(side="left",fill="x",expand=True,padx=(2,0))
        lr2=ttk.Frame(layers); lr2.pack(fill="x",pady=4)
        ttk.Button(lr2,text="▲",command=lambda:self.move_layer(-1)).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(lr2,text="▼",command=lambda:self.move_layer(1)).pack(side="left",fill="x",expand=True,padx=2)
        ttk.Button(lr2,text="DELETE",command=self.delete_layer).pack(side="left",fill="x",expand=True,padx=(2,0))
        lr3=ttk.Frame(layers); lr3.pack(fill="x",pady=(0,4))
        ttk.Button(lr3,text="SHOW / HIDE",command=self.toggle_layer_visibility).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(lr3,text="RENAME",command=self.rename_layer).pack(side="left",fill="x",expand=True,padx=(2,0))
        ttk.Label(layers,text="Combine selected layer").pack(anchor="w",pady=(8,2))
        self.layer_combine=tk.StringVar(value="Add")
        lc=ttk.Combobox(layers,textvariable=self.layer_combine,state="readonly",values=["Add","Subtract","Intersect"],width=18)
        lc.pack(fill="x"); lc.bind("<<ComboboxSelected>>",self.change_layer_combine)
        self.layer_status=ttk.Label(layers,text="MASK 1 / 1"); self.layer_status.pack(anchor="w",pady=(8,0))
        title=ttk.Frame(panel); title.pack(fill="x")
        ttk.Label(title,text="GoFit // ゴーフィット",style="Title.TLabel").pack(side="left",fill="x",expand=True)
        title_actions=ttk.Frame(title); title_actions.pack(side="right")
        ttk.Button(title_actions,text="?",width=3,command=self.open_help_center).pack(side="left",padx=(0,5))
        ttk.Checkbutton(title_actions,text="DARK",variable=self.dark_mode,command=self.apply_theme).pack(side="left")
        ttk.Label(panel,text=f"PROTOTYPE 0003 // 試作計画 0003 // DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程 // BUILD {BUILD_VERSION}").pack(anchor="w",pady=(0,12))
        ttk.Button(panel,text="Open image",command=self.open_image).pack(fill="x")
        # Compact command deck // 操作系
        cmd1=ttk.Frame(panel); cmd1.pack(fill="x",pady=(6,2))
        self.undo_btn=ttk.Button(cmd1,text="↶  UNDO",command=self.undo)
        self.undo_btn.pack(side="left",fill="x",expand=True,padx=(0,2))
        self.redo_btn=ttk.Button(cmd1,text="↷  REDO",command=self.redo)
        self.redo_btn.pack(side="left",fill="x",expand=True,padx=2)
        ttk.Button(cmd1,text="⟳  RESET",command=self.contextual_reset).pack(side="left",fill="x",expand=True,padx=(2,0))
        cmd2=ttk.Frame(panel); cmd2.pack(fill="x",pady=(2,8))
        ttk.Button(cmd2,text="▣  SAVE",command=self.save_png).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(cmd2,text="▣+  SAVE AS",command=self.export_png).pack(side="left",fill="x",expand=True,padx=(2,0))
        cmd3=ttk.Frame(panel); cmd3.pack(fill="x",pady=(0,8))
        ttk.Button(cmd3,text="▤  SAVE PROJECT",command=self.save_project).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(cmd3,text="▤  OPEN PROJECT",command=self.open_project).pack(side="left",fill="x",expand=True,padx=(2,0))
        ttk.Separator(panel).pack(fill="x",pady=10)
        imagehead=ttk.Frame(panel); imagehead.pack(fill="x")
        ttk.Label(imagehead,text="Image transform",font=("Segoe UI",10,"bold")).pack(side="left")
        self.image_expanded=True; self.image_disclosure=ttk.Button(imagehead,text="▼",width=3,command=self.toggle_image_collapse); self.image_disclosure.pack(side="right")
        self.image_section=ttk.Frame(panel); self.image_section.pack(fill="x")
        ims=self.image_section
        self.image_zoom=self.control(ims,"Image zoom",10,500,100,"%",1)
        self.image_x=self.control(ims,"Image X",-200,300,50,"%",1)
        self.image_y=self.control(ims,"Image Y",-200,300,50,"%",1)
        self.image_rotation=self.control(ims,"Image rotation",-180,180,0,"°",1)
        self.image_skew_x=self.control(ims,"Image perspective X",-60,60,0,"°",1)
        self.image_skew_y=self.control(ims,"Image perspective Y",-60,60,0,"°",1)
        self.image_turn_x=self.control(ims,"Image 3D turn X",-70,70,0,"°",1)
        self.image_turn_y=self.control(ims,"Image 3D turn Y",-70,70,0,"°",1)
        self.show_image_bounds=tk.BooleanVar(value=True)
        iq=ttk.Frame(ims); iq.pack(fill="x",pady=(7,2))
        ttk.Button(iq,text="CENTER",command=self.center_image).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(iq,text="FIT",command=self.fit_image).pack(side="left",fill="x",expand=True,padx=2)
        ttk.Button(iq,text="FILL",command=self.fill_image).pack(side="left",fill="x",expand=True,padx=(2,0))
        ttk.Label(ims,text="Left-drag move · Right-drag rotate · Ctrl+right-drag perspective · Ctrl+Alt+right-drag 3D turn · Shift axis-lock",style="Hint.TLabel",wraplength=310).pack(anchor="w",pady=(5,0))
        self.ai_card=tk.Frame(panel,bd=0,highlightthickness=1,highlightbackground="#62e6c8",bg="#171d28",cursor="hand2")
        self.ai_card.pack(fill="x",pady=(14,5))
        isolatehead=tk.Frame(self.ai_card,bg="#171d28",cursor="hand2"); isolatehead.pack(fill="x",padx=9,pady=(7,2))
        self.isolation_heading=tk.Label(isolatehead,text="◇  EXPERIMENTAL SUBJECT ISOLATION // 被写体分離",font=("Consolas",9,"bold"),fg="#62e6c8",bg="#171d28",anchor="w",cursor="hand2")
        self.isolation_heading.pack(side="left",fill="x",expand=True)
        self.isolation_expanded=False
        self.isolation_disclosure=ttk.Button(isolatehead,text="▶",width=3,command=self.toggle_isolation_collapse); self.isolation_disclosure.pack(side="right")
        self.ai_card_subtitle=tk.Label(self.ai_card,text="LOCAL AI // OPTIONAL MODULE",font=("Consolas",8),fg="#aab4c2",bg="#171d28",anchor="w",cursor="hand2")
        self.ai_card_subtitle.pack(fill="x",padx=11,pady=(0,7))
        for widget in (self.ai_card,isolatehead,self.isolation_heading,self.ai_card_subtitle):widget.bind("<Button-1>",lambda e:self.toggle_isolation_collapse())
        self.isolation_section=ttk.Frame(panel)
        self.isolation_model=tk.StringVar(value="Balanced / General")
        ttk.Label(self.isolation_section,text="LOCAL NEURAL SEGMENTATION MODULE",style="Hint.TLabel").pack(anchor="w",pady=(2,5))
        imc=ttk.Combobox(self.isolation_section,textvariable=self.isolation_model,state="readonly",values=["Fast Draft","Everyday / General","Balanced / General","Best Quality","Portrait","Illustration"])
        imc.pack(fill="x")
        self.isolation_refine=tk.BooleanVar(value=False)
        self.isolation_clean=tk.BooleanVar(value=False)
        self.isolation_decontaminate=tk.BooleanVar(value=False)
        ttk.Checkbutton(self.isolation_section,text="Refine hair / soft edges",variable=self.isolation_refine).pack(anchor="w",pady=(5,0))
        ttk.Checkbutton(self.isolation_section,text="Clean generated mask",variable=self.isolation_clean).pack(anchor="w")
        ttk.Checkbutton(self.isolation_section,text="Remove edge color fringe",variable=self.isolation_decontaminate).pack(anchor="w")
        ir=ttk.Frame(self.isolation_section); ir.pack(fill="x",pady=(7,3))
        self.isolate_btn=ttk.Button(ir,text="⚠ ISOLATE SUBJECT",command=self.isolate_subject); self.isolate_btn.pack(side="left",fill="x",expand=True,padx=(0,2))
        self.restore_subject_btn=ttk.Button(ir,text="↶ RESTORE ORIGINAL",command=self.restore_original_source); self.restore_subject_btn.pack(side="left",fill="x",expand=True,padx=(2,0))
        imask=ttk.Frame(self.isolation_section); imask.pack(fill="x",pady=(2,3))
        ttk.Button(imask,text="SUBJECT",command=self.apply_subject_mask).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(imask,text="BACKGROUND",command=self.apply_background_mask).pack(side="left",fill="x",expand=True,padx=2)
        ttk.Button(imask,text="EXPORT MASK…",command=self.export_subject_mask).pack(side="left",fill="x",expand=True,padx=(2,0))
        ttk.Separator(self.isolation_section).pack(fill="x",pady=7)
        repairhead=ttk.Frame(self.isolation_section); repairhead.pack(fill="x")
        ttk.Label(repairhead,text="MASK REPAIR // 補修",font=("Consolas",9,"bold")).pack(side="left")
        self.mask_repair_enabled=tk.BooleanVar(value=False)
        ttk.Checkbutton(repairhead,text="EDIT ON CANVAS",variable=self.mask_repair_enabled,command=self.toggle_mask_repair).pack(side="right")
        self.mask_repair_mode=tk.StringVar(value="Erase")
        mrmode=ttk.Frame(self.isolation_section); mrmode.pack(fill="x",pady=(5,2))
        ttk.Radiobutton(mrmode,text="ERASE",value="Erase",variable=self.mask_repair_mode,command=self.update_edit_status).pack(side="left")
        ttk.Radiobutton(mrmode,text="RESTORE",value="Restore",variable=self.mask_repair_mode,command=self.update_edit_status).pack(side="left",padx=(8,0))
        self.mask_repair_shape=tk.StringVar(value="Circle")
        shape=ttk.Combobox(self.isolation_section,textvariable=self.mask_repair_shape,state="readonly",values=["Circle","Square","Curve In","Curve Out"])
        shape.pack(fill="x",pady=(2,0))
        self.mask_repair_size=self.control(self.isolation_section,"Brush size",1,4000,160,"px",1)
        self.mask_repair_hardness=self.control(self.isolation_section,"Hardness",0,100,80,"%",1)
        self.mask_repair_strength=self.control(self.isolation_section,"Strength",1,100,100,"%",1)
        self.mask_repair_angle=self.control(self.isolation_section,"Brush angle",-180,180,0,"°",1)
        self.mask_repair_view=tk.StringVar(value="Overlay")
        viewrow=ttk.Frame(self.isolation_section); viewrow.pack(fill="x",pady=(5,2))
        ttk.Label(viewrow,text="Repair view").pack(side="left")
        vc=ttk.Combobox(viewrow,textvariable=self.mask_repair_view,state="readonly",values=["Image","Overlay","Mask"],width=12); vc.pack(side="right"); vc.bind("<<ComboboxSelected>>",lambda e:self.schedule_preview(0))
        nav=ttk.Frame(self.isolation_section); nav.pack(fill="x",pady=(4,2))
        ttk.Label(nav,text="View zoom").pack(side="left")
        ttk.Button(nav,text="−",width=3,command=lambda:self.repair_zoom_button(1/1.25)).pack(side="left",padx=(8,2))
        self.repair_zoom_label=tk.StringVar(value="100%")
        ttk.Label(nav,textvariable=self.repair_zoom_label,style="Tech.TLabel",width=7,anchor="center").pack(side="left")
        ttk.Button(nav,text="+",width=3,command=lambda:self.repair_zoom_button(1.25)).pack(side="left",padx=2)
        ttk.Button(nav,text="FIT",command=self.repair_view_fit).pack(side="right")
        history=ttk.Frame(self.isolation_section); history.pack(fill="x",pady=(3,2))
        ttk.Button(history,text="↶ STROKE",command=self.undo_mask_repair).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(history,text="↷ STROKE",command=self.redo_mask_repair).pack(side="left",fill="x",expand=True,padx=2)
        ttk.Button(history,text="RESET AI MASK",command=self.reset_ai_mask).pack(side="left",fill="x",expand=True,padx=(2,0))
        ttk.Label(self.isolation_section,text="Left-drag paint · Wheel size · Ctrl+wheel view zoom · Middle / Shift-drag / Space+drag pan · Right-drag rotate · Alt reverses tool",style="Hint.TLabel",wraplength=310).pack(anchor="w",pady=(2,4))
        self.isolation_status=tk.StringVar(value="MODULE STATUS // CHECKING")
        ttk.Label(self.isolation_section,textvariable=self.isolation_status,style="Status.TLabel",wraplength=310).pack(anchor="w",pady=(3,0))
        ttk.Label(self.isolation_section,text="Models download locally on first use. They are not bundled with GoFit.",style="Hint.TLabel",wraplength=310).pack(anchor="w",pady=(3,0))
        self.isolation_status.set("MODULE STATUS // CHECKING IN BACKGROUND")

        ttk.Label(panel,text="Target ratio",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(16,4))
        self.ratio=tk.StringVar(value="16:9"); rr=ttk.Frame(panel); rr.pack(fill="x")
        for n in PRESETS: ttk.Radiobutton(rr,text=n,value=n,variable=self.ratio,command=self.change_ratio).pack(side="left")
        bghead=ttk.Frame(panel); bghead.pack(fill="x",pady=(16,4))
        ttk.Label(bghead,text="Canvas background",font=("Segoe UI",10,"bold")).pack(side="left")
        self.bg_expanded=True; self.bg_disclosure=ttk.Button(bghead,text="▼",width=3,command=self.toggle_bg_collapse); self.bg_disclosure.pack(side="right")
        self.bg_section=ttk.Frame(panel); self.bg_section.pack(fill="x"); bgsec=self.bg_section
        self.bg_mode=tk.StringVar(value="Solid color")
        bgm=ttk.Combobox(bgsec,textvariable=self.bg_mode,state="readonly",values=["Solid color","Gradient","Blurred image","Mirror","Image","Transparent"]); bgm.pack(fill="x",pady=(0,5)); bgm.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(),self.checkpoint()))
        brow=ttk.Frame(bgsec); brow.pack(fill="x")
        ttk.Button(brow,text="COLOR 1…",command=self.pick_color).pack(side="left",fill="x",expand=True,padx=(0,3))
        ttk.Button(brow,text="COLOR 2…",command=self.pick_color2).pack(side="left",fill="x",expand=True,padx=3)
        ttk.Button(brow,text="BG IMAGE…",command=self.choose_background_image).pack(side="left",fill="x",expand=True,padx=(3,0))
        gd=ttk.Frame(bgsec); gd.pack(fill="x",pady=(5,0)); ttk.Label(gd,text="Gradient direction").pack(side="left")
        gdc=ttk.Combobox(gd,textvariable=self.gradient_direction,state="readonly",values=["Vertical","Horizontal","Diagonal ↘","Diagonal ↙","Radial"],width=14); gdc.pack(side="right"); gdc.bind("<<ComboboxSelected>>",lambda e:(self.bg_mode.set("Gradient"),self.schedule_preview(0),self.checkpoint()))
        fitrow=ttk.Frame(panel); fitrow.pack(fill="x",pady=(5,0)); ttk.Label(fitrow,text="Foreground fill").pack(side="left")
        self.foreground_mode=tk.StringVar(value="Contain")
        fgc=ttk.Combobox(fitrow,textvariable=self.foreground_mode,state="readonly",values=["Contain","Cover canvas"],width=14); fgc.pack(side="right"); fgc.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(0),self.checkpoint()))
        self.blur_radius=self.control(bgsec,"Background blur",0,80,24,"px",1)
        self.bg_darkness=self.control(bgsec,"Background darken",0,80,15,"%",1)
        self.bg_zoom=self.control(bgsec,"Background zoom",100,180,112,"%",1)
        ttk.Separator(panel).pack(fill="x",pady=14)
        self.glyph_enabled=tk.BooleanVar(value=True); self.glyph_expanded=True; self._glyph_anim_job=None
        glyphhead=ttk.Frame(panel); glyphhead.pack(fill="x",pady=(0,5))
        ttk.Checkbutton(glyphhead,text="ENABLE GLYPH MASK",variable=self.glyph_enabled,command=self.toggle_glyph_enabled).pack(side="left")
        self.glyph_disclosure=ttk.Button(glyphhead,text="▼",width=3,command=self.toggle_glyph_collapse); self.glyph_disclosure.pack(side="right")
        self.glyph_section=ttk.Frame(panel); self.glyph_section.pack(fill="x")
        gs=self.glyph_section
        ttk.Label(gs,text="Glyph mask",font=("Segoe UI",10,"bold")).pack(anchor="w")
        ttk.Button(gs,text="Choose .TTF / .OTF font",command=self.choose_font).pack(fill="x",pady=(5,6))
        self.font_label=ttk.Label(gs,text="Using Windows default font"); self.font_label.pack(anchor="w")
        gr=ttk.Frame(gs); gr.pack(fill="x",pady=7); ttk.Label(gr,text="Glyph").pack(side="left")
        self.glyph_var=tk.StringVar(value="O")
        ttk.Button(gr,text="PICK…",command=self.open_glyph_picker).pack(side="right",padx=(5,0))
        ge=ttk.Entry(gr,textvariable=self.glyph_var,width=6); ge.pack(side="right"); ge.bind("<KeyRelease>",lambda e:self.on_glyph())
        self.size=self.control(gs,"Size",10,2000,220,"%",1)
        self.xpos=self.control(gs,"X position",-200,300,50,"%",1)
        self.ypos=self.control(gs,"Y position",-200,300,50,"%",1)
        self.rotation=self.control(gs,"Rotation",-180,180,0,"°",1)
        self.xstretch=self.control(gs,"X stretch",10,500,100,"%",1)
        self.ystretch=self.control(gs,"Y stretch",10,500,100,"%",1)
        self.glyph_visibility=self.control(gs,"Glyph opacity",0,100,100,"%",1)
        self.glyph_reveal=self.control(gs,"Glyph reveal",0,100,100,"%",1)
        revealrow=ttk.Frame(gs); revealrow.pack(fill="x",pady=(3,0)); ttk.Label(revealrow,text="Reveal direction").pack(side="left")
        self.reveal_direction=tk.StringVar(value="Top to bottom")
        rdc=ttk.Combobox(revealrow,textvariable=self.reveal_direction,state="readonly",values=["Top to bottom","Bottom to top","Left to right","Right to left","Center out"],width=16); rdc.pack(side="right"); rdc.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(0),self.checkpoint()))
        self.border_width=self.control(gs,"Mask border",0,60,0,"px",1)
        stylerow=ttk.Frame(gs); stylerow.pack(fill="x",pady=(3,0)); ttk.Label(stylerow,text="Border style").pack(side="left")
        self.border_style=tk.StringVar(value="Solid")
        bsc=ttk.Combobox(stylerow,textvariable=self.border_style,state="readonly",values=["Solid","Scallop","Repeated glyph"],width=16); bsc.pack(side="right"); bsc.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(0),self.checkpoint()))
        placerow=ttk.Frame(gs); placerow.pack(fill="x",pady=(3,0)); ttk.Label(placerow,text="Border placement").pack(side="left")
        self.border_placement=tk.StringVar(value="Outside")
        bpc=ttk.Combobox(placerow,textvariable=self.border_placement,state="readonly",values=["Inside","Center","Outside"],width=16); bpc.pack(side="right"); bpc.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(0),self.checkpoint()))
        dgrow=ttk.Frame(gs); dgrow.pack(fill="x",pady=(3,0)); ttk.Label(dgrow,text="Decoration glyph").pack(side="left")
        self.decoration_glyph=tk.StringVar(value="●")
        dge=ttk.Entry(dgrow,textvariable=self.decoration_glyph,width=5); dge.pack(side="right"); dge.bind("<KeyRelease>",lambda e:(self.schedule_preview(),self.checkpoint()))
        self.repeat_size=self.control(gs,"Decoration size",3,80,18,"px",1)
        self.repeat_spacing=self.control(gs,"Decoration spacing",2,100,24,"px",1)
        ttk.Separator(gs).pack(fill="x",pady=8)
        ttk.Label(gs,text="Mask copies",font=("Segoe UI",10,"bold")).pack(anchor="w")
        copyrow=ttk.Frame(gs); copyrow.pack(fill="x",pady=(3,0)); ttk.Label(copyrow,text="Layout").pack(side="left")
        self.copy_layout=tk.StringVar(value="Single")
        cpc=ttk.Combobox(copyrow,textvariable=self.copy_layout,state="readonly",values=["Single","Row","Column","Grid"],width=16); cpc.pack(side="right"); cpc.bind("<<ComboboxSelected>>",lambda e:(self.schedule_preview(0),self.checkpoint()))
        self.copy_count=self.control(gs,"Copies",1,50,1,"",1)
        self.copy_columns=self.control(gs,"Grid columns",1,12,4,"",1)
        self.copy_x_spacing=self.control(gs,"Copy X spacing",-200,200,30,"%",1)
        self.copy_y_spacing=self.control(gs,"Copy Y spacing",-200,200,30,"%",1)
        self.copy_scale_step=self.control(gs,"Scale step",-25,25,0,"%",1)
        self.copy_rotation_step=self.control(gs,"Rotation step",-90,90,0,"°",1)
        mq=ttk.Frame(gs); mq.pack(fill="x",pady=(7,0))
        ttk.Button(mq,text="CENTER MASK",command=self.center_mask).pack(side="left",fill="x",expand=True,padx=(0,2))
        ttk.Button(mq,text="CONVERT COPIES → LAYERS",command=self.convert_copies_to_layers).pack(side="left",fill="x",expand=True,padx=(2,0))
        borderrow=ttk.Frame(gs); borderrow.pack(fill="x",pady=(4,0))
        ttk.Label(borderrow,text="Border color").pack(side="left")
        self.border_color="#ff9b8f"
        ttk.Button(borderrow,text="COLOR…",command=self.pick_border_color).pack(side="right")
        self.invert=tk.BooleanVar(value=False); ttk.Checkbutton(gs,text="Invert mask",variable=self.invert,command=self.schedule_preview).pack(anchor="w",pady=(7,0))
        self.show_outline=tk.BooleanVar(value=True)
        self.show_mask=tk.BooleanVar(value=False)
        ttk.Separator(panel).pack(fill="x",pady=14)
        guidehead=ttk.Frame(panel); guidehead.pack(fill="x")
        ttk.Label(guidehead,text="View / Guides",font=("Segoe UI",10,"bold")).pack(side="left")
        self.guides_expanded=False; self.guides_disclosure=ttk.Button(guidehead,text="▶",width=3,command=self.toggle_guides_collapse); self.guides_disclosure.pack(side="right")
        self.guides_section=ttk.Frame(panel)
        ttk.Checkbutton(self.guides_section,text="Mask outline + bounds",variable=self.show_outline,command=self.schedule_preview).pack(anchor="w",pady=(5,0))
        ttk.Checkbutton(self.guides_section,text="Image bounds",variable=self.show_image_bounds,command=self.schedule_preview).pack(anchor="w")
        ttk.Checkbutton(self.guides_section,text="Mask debug",variable=self.show_mask,command=self.schedule_preview).pack(anchor="w")
        self.show_grid=tk.BooleanVar(value=False)
        self.snap_grid=tk.BooleanVar(value=False)
        self.grid_thirds=tk.BooleanVar(value=True)
        ttk.Checkbutton(self.guides_section,text="Canvas grid",variable=self.show_grid,command=self.schedule_preview).pack(anchor="w",pady=(5,0))
        ttk.Checkbutton(self.guides_section,text="Snap to grid",variable=self.snap_grid,command=self.schedule_preview).pack(anchor="w")
        ttk.Checkbutton(self.guides_section,text="Rule of thirds emphasis",variable=self.grid_thirds,command=self.schedule_preview).pack(anchor="w")
        self.grid_divisions=self.control(self.guides_section,"Grid divisions",2,32,12,"",1)
        self.grid_opacity=self.control(self.guides_section,"Grid opacity",5,100,30,"%",1)
        ttk.Separator(panel).pack(fill="x",pady=14)
        self.canvas=tk.Canvas(viewer,bg="#111318",highlightthickness=0); self.canvas.grid(row=0,column=0,sticky="nsew")
        statusbar=ttk.Frame(viewer,padding=(6,4)); statusbar.grid(row=1,column=0,sticky="ew")
        statusbar.columnconfigure(1,weight=1)
        self.edit_status=tk.StringVar(value="EDITING: IMAGE")
        ttk.Label(statusbar,textvariable=self.edit_status,style="Status.TLabel").grid(row=0,column=0,sticky="w",padx=(0,14))
        self.control_status=tk.StringVar(value="")
        self.shortcut_menu=tk.Menu(statusbar,tearoff=False,font=("Consolas",9,"normal"))
        shortcut_button=ttk.Menubutton(statusbar,text="SHORTCUTS")
        shortcut_button.configure(menu=self.shortcut_menu)
        shortcut_button.grid(row=0,column=2,sticky="e")
        self.refresh_shortcut_menu()
        techrow=ttk.Frame(statusbar); techrow.grid(row=0,column=1,sticky="ew")
        ttk.Label(techrow,text="SOURCE:",style="Tech.TLabel").pack(side="left")
        self.source_name_status=tk.StringVar(value="—")
        self.source_name_label=ttk.Label(techrow,textvariable=self.source_name_status,style="SourceLink.TLabel",cursor="hand2"); self.source_name_label.pack(side="left",padx=(4,0))
        self.source_name_label.bind("<Enter>",self.show_source_path_popup); self.source_name_label.bind("<Leave>",self.schedule_hide_source_path_popup)
        self.tech_status=tk.StringVar(value="   ·   OUTPUT: 1600×900 · 16:9 · PNG")
        ttk.Label(techrow,textvariable=self.tech_status,style="Tech.TLabel").pack(side="left")
        self._path_popup=None; self._path_popup_hide_job=None
        self.canvas.create_text(400,300,fill="#9aa3af",text="Open an image to begin",font=("Segoe UI",16))
        self.canvas.bind("<ButtonPress-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag_move)
        self.canvas.bind("<ButtonRelease-1>", self.drag_end)
        self.canvas.bind("<ButtonPress-3>", self.rotate_drag_start)
        self.canvas.bind("<B3-Motion>", self.rotate_drag_move)
        self.canvas.bind("<ButtonRelease-3>", self.rotate_drag_end)
        self.canvas.bind("<Control-ButtonPress-3>", self.perspective_drag_start)
        self.canvas.bind("<Control-B3-Motion>", self.perspective_drag_move)
        self.canvas.bind("<Control-ButtonRelease-3>", self.perspective_drag_end)
        self.canvas.bind("<Control-Alt-ButtonPress-3>", self.turn3d_drag_start)
        self.canvas.bind("<Control-Alt-B3-Motion>", self.turn3d_drag_move)
        self.canvas.bind("<Control-Alt-ButtonRelease-3>", self.turn3d_drag_end)
        self.canvas.bind("<Alt-ButtonPress-3>", self.image_rotate_drag_start)
        self.canvas.bind("<Alt-B3-Motion>", self.image_rotate_drag_move)
        self.canvas.bind("<Alt-ButtonRelease-3>", self.image_rotate_drag_end)
        self.canvas.bind("<MouseWheel>", self.mouse_wheel)
        self.canvas.bind("<Motion>", self.repair_motion)
        self.canvas.bind("<ButtonPress-2>",self.repair_pan_start)
        self.canvas.bind("<B2-Motion>",self.repair_pan_move)
        self.canvas.bind("<ButtonRelease-2>",self.repair_pan_end)
        self.canvas.bind("<Shift-ButtonPress-1>",self.repair_pan_start)
        self.canvas.bind("<Shift-B1-Motion>",self.repair_pan_move)
        self.canvas.bind("<Shift-ButtonRelease-1>",self.repair_pan_end)
        self.bind_all("<KeyPress-space>",self.repair_space_press)
        self.bind_all("<KeyRelease-space>",self.repair_space_release)
        self.bind_all("<Control-plus>",lambda e:self.repair_zoom_button(1.25) if self.mask_repair_enabled.get() else None)
        self.bind_all("<Control-equal>",lambda e:self.repair_zoom_button(1.25) if self.mask_repair_enabled.get() else None)
        self.bind_all("<Control-minus>",lambda e:self.repair_zoom_button(1/1.25) if self.mask_repair_enabled.get() else None)
        self.canvas.bind("<Shift-MouseWheel>", self.shift_mouse_wheel)
        self.canvas.bind("<Control-MouseWheel>", self.image_mouse_wheel)
        self.canvas.bind("<Control-Shift-MouseWheel>", self.image_shift_mouse_wheel)
        self.canvas.bind("<Alt-ButtonPress-1>", self.image_drag_start)
        self.canvas.bind("<Alt-B1-Motion>", self.image_drag_move)
        self.canvas.bind("<Alt-ButtonRelease-1>", self.image_drag_end)
        self.canvas.focus_set()
        self._drag_last = None
        self._rotate_drag_last = None
        self._image_rotate_drag_last = None
        self._perspective_drag_last = None
        self._turn3d_drag_last = None
        self._drag_origin = None
        self._drag_axis = None
        self._image_drag_origin = None
        self._image_drag_axis = None
        self._preview_rect = None
        self._hud_text = None
        self._hud_job = None
        self._axis_guide = None
        self._snap_guide = None

    def _show_startup_splash(self):
        splash=tk.Toplevel(self); self._startup_splash=splash
        splash.overrideredirect(True); splash.configure(bg="#0c1017"); splash.attributes("-topmost",True)
        w,h=520,330; sw=splash.winfo_screenwidth(); sh=splash.winfo_screenheight(); splash.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        cv=tk.Canvas(splash,width=w,height=h,bg="#0c1017",highlightthickness=0); cv.pack(fill="both",expand=True); self._splash_canvas=cv
        cv.create_text(260,42,text="GoFit // ゴーフィット",fill="#62e6c8",font=("Consolas",20,"bold"))
        cv.create_text(260,70,text=f"PROTOTYPE 0003 // BUILD {BUILD_VERSION}",fill="#ff9b8f",font=("Consolas",9,"bold"))
        self._splash_outer=(125,105,395,235); cv.create_rectangle(*self._splash_outer,outline="#62e6c8",width=2)
        self._splash_fill=cv.create_rectangle(255,165,265,175,fill="#62e6c8",outline="")
        art=self._load_help_art((76,76)) if hasattr(self,"_load_help_art") else None
        self._splash_logo_photo=art
        self._splash_logo=cv.create_image(260,170,image=art) if art else cv.create_rectangle(248,158,272,182,fill="#ff9b8f",outline="")
        self._splash_status=cv.create_text(260,272,text="STARTING INTERFACE",fill="#f5efdf",font=("Consolas",9,"bold"))
        cv.create_text(260,300,text="FIT THE IMAGE. BREAK THE RECTANGLE.",fill="#aab4c2",font=("Consolas",8))
        splash.update_idletasks()

    def _animate_startup_splash(self):
        splash=getattr(self,"_startup_splash",None)
        if not splash or not splash.winfo_exists():return
        self._splash_phase+=1; q=min(1.0,self._splash_phase/42)
        l,t,r,b=self._splash_outer; cx=(l+r)/2; cy=(t+b)/2
        halfw=(r-l-14)*q/2; halfh=(b-t-14)*q/2
        colors=("#62e6c8","#ff9b8f","#e8c85a","#6ca8ff")
        self._splash_canvas.coords(self._splash_fill,cx-halfw,cy-halfh,cx+halfw,cy+halfh)
        self._splash_canvas.itemconfigure(self._splash_fill,fill=colors[(self._splash_phase//8)%len(colors)])
        stages=((0,"STARTING INTERFACE"),(12,"LOADING IMAGE ENGINE"),(24,"CHECKING LOCAL AI MODULE"),(38,"READY"))
        text=max((txt for n,txt in stages if self._splash_phase>=n),key=lambda x:next(n for n,txt in stages if txt==x))
        self._splash_canvas.itemconfigure(self._splash_status,text=text)
        if q>=1 and (self._ai_module_state!="checking" or self._splash_phase>=55):
            splash.destroy(); self.deiconify(); self.lift(); self.focus_force(); return
        self.after(28,self._animate_startup_splash)

    def apply_window_icon(self, window):
        ico=self.resource_path("GoFit.ico"); png=self.resource_path("GoFit.png")
        try:
            if os.name=="nt" and os.path.exists(ico):window.iconbitmap(ico)
        except Exception:pass
        try:
            if os.path.exists(png):
                with Image.open(png) as icon_file:
                    icon=icon_file.convert("RGBA")
                    icon.thumbnail((64,64),Image.Resampling.LANCZOS)
                    self._app_icon_photo=ImageTk.PhotoImage(icon); window.iconphoto(True,self._app_icon_photo)
        except Exception:pass

    def resource_path(self, name):
        """Resolve bundled assets in source and PyInstaller builds."""
        base=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base,name)

    def _format_bytes(self, value):
        size=float(max(0,value))
        for unit in ("B","KB","MB","GB","TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.0f} {unit}" if unit in ("B","KB") else f"{size:.1f} {unit}"
            size/=1024

    def _model_roots(self):
        roots=[]
        configured=os.environ.get("U2NET_HOME")
        if configured: roots.append(os.path.abspath(os.path.expanduser(configured)))
        roots.extend([
            os.path.join(os.path.expanduser("~"),".rembg","models"),
            os.path.join(os.path.expanduser("~"),".u2net"),
        ])
        unique=[]
        for root in roots:
            if root not in unique: unique.append(root)
        return unique

    def _model_files(self):
        found=[]
        seen=set()
        for root in self._model_roots():
            if not os.path.isdir(root): continue
            for folder,_,names in os.walk(root):
                for name in names:
                    path=os.path.join(folder,name)
                    if path in seen: continue
                    try:size=os.path.getsize(path)
                    except OSError:continue
                    seen.add(path); found.append((path,size))
        return sorted(found,key=lambda item:item[0].lower())

    def _selected_model_is_downloaded(self):
        model=self._selected_rembg_model().lower()
        for path,_ in self._model_files():
            base=os.path.basename(path).lower()
            parent=os.path.basename(os.path.dirname(path)).lower()
            if model in base or model == parent:return True
        return False

    def _open_folder(self,path):
        os.makedirs(path,exist_ok=True)
        try:
            if os.name=="nt":os.startfile(path)
            elif sys.platform=="darwin":subprocess.Popen(["open",path])
            else:subprocess.Popen(["xdg-open",path])
        except Exception as exc:messagebox.showerror(APP_NAME,f"Could not open folder:\n{exc}")

    def _copy_text(self,text):
        self.clipboard_clear(); self.clipboard_append(text); self.update()

    def refresh_shortcut_menu(self):
        if not hasattr(self,"shortcut_menu"):return
        menu=self.shortcut_menu
        menu.delete(0,"end")
        menu.add_command(label="CANVAS",state="disabled")
        menu.add_command(label="Left-drag       Move image or mask")
        menu.add_command(label="Mouse wheel     Scale image or mask")
        menu.add_command(label="Right-drag      Rotate image or mask")
        menu.add_command(label="Alt + drag      Move source image")
        menu.add_command(label="Ctrl + wheel    Zoom source image")
        menu.add_command(label="Ctrl + Shift + wheel  Rotate source image")
        menu.add_command(label="Ctrl + right-drag       Perspective")
        menu.add_command(label="Ctrl + Alt + right-drag 3D turn")
        menu.add_separator()
        menu.add_command(label="PROJECT + HISTORY",state="disabled")
        menu.add_command(label="Ctrl+Z          Undo")
        menu.add_command(label="Ctrl+Y          Redo")
        menu.add_command(label="Ctrl+D          Duplicate mask layer")
        menu.add_command(label="Delete          Delete mask layer")
        menu.add_command(label="Arrow keys      Nudge image or mask")
        menu.add_command(label="Shift + arrows  Nudge 10 units")
        menu.add_command(label="R               Reset mask controls")
        menu.add_command(label="0               Reset image transform")
        menu.add_separator()
        menu.add_command(label="MASK REPAIR",state="disabled")
        menu.add_command(label="Left-drag       Paint repair mask")
        menu.add_command(label="Alt + drag      Reverse erase / restore")
        menu.add_command(label="Wheel           Brush size")
        menu.add_command(label="Shift + wheel   Fine brush size")
        menu.add_command(label="Ctrl + wheel    Repair view zoom")
        menu.add_command(label="Middle-drag     Pan repair view")
        menu.add_command(label="Shift-drag      Pan repair view")
        menu.add_command(label="Space + drag    Pan repair view")
        menu.add_command(label="Right-drag      Rotate brush tip")
        menu.add_separator()
        menu.add_command(label="Open Help Center",command=self.open_help_center)

    def _load_help_art(self,size=(190,190)):
        path=self.resource_path("GoFit.png")
        if not os.path.exists(path):
            path=self.resource_path("gofit.jpg")
        if not os.path.exists(path):return None
        try:
            with Image.open(path) as image_file:
                im=image_file.convert("RGBA"); im.thumbnail(size,Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(im)
        except Exception:return None

    def open_help_center(self,initial_tab=0):
        win=tk.Toplevel(self); win.title("GoFit // HELP + SYSTEM"); win.geometry("760x650"); win.minsize(650,520); win.transient(self); self.apply_window_icon(win)
        outer=ttk.Frame(win,padding=14); outer.pack(fill="both",expand=True)
        head=ttk.Frame(outer); head.pack(fill="x",pady=(0,10))
        self._help_art_photo=self._load_help_art((116,116))
        if self._help_art_photo:ttk.Label(head,image=self._help_art_photo).pack(side="left",padx=(0,14))
        ht=ttk.Frame(head); ht.pack(side="left",fill="both",expand=True)
        ttk.Label(ht,text="GoFit // ゴーフィット",style="Title.TLabel").pack(anchor="w")
        ttk.Label(ht,text=f"PROTOTYPE 0003 // BUILD {BUILD_VERSION}",style="Status.TLabel").pack(anchor="w",pady=(3,8))
        ttk.Label(ht,text="Fit the image. Break the rectangle.",style="Hint.TLabel").pack(anchor="w")
        book=ttk.Notebook(outer); book.pack(fill="both",expand=True)
        quick=ttk.Frame(book,padding=14); storage=ttk.Frame(book,padding=14); about=ttk.Frame(book,padding=14)
        book.add(quick,text="QUICK START"); book.add(storage,text="AI MODEL STORAGE"); book.add(about,text="ABOUT")
        quick_text=("CANVAS CONTROLS\n\n"
                    "Left-drag   Move active image or mask\n"
                    "Mouse wheel   Scale / zoom\n"
                    "Right-drag   Rotate\n"
                    "Shift   Axis lock while dragging\n"
                    "Ctrl + right-drag   Perspective\n"
                    "Ctrl + Alt + right-drag   3D turn\n\n"
                    "The SHORTCUTS menu in the bottom status bar lists all canvas, history, and mask-repair shortcuts.\n\n"
                    "KEYBOARD\n\n"
                    "Ctrl+Z Undo   Ctrl+Y Redo   Ctrl+D Duplicate mask\n"
                    "Delete Remove mask   Arrow keys Nudge\n"
                    "R Reset mask   0 Reset image\n\n"
                    "Subject Isolation runs locally. A model downloads only when you first use a model that is not already stored.")
        ttk.Label(quick,text=quick_text,justify="left",wraplength=650).pack(anchor="nw")
        path_var=tk.StringVar(); total_var=tk.StringVar(); count_var=tk.StringVar()
        ttk.Label(storage,text="LOCAL NEURAL SEGMENTATION // STORAGE",style="Status.TLabel").pack(anchor="w")
        ttk.Label(storage,text="Models are separate from GoFit. Removing them frees disk space; using that model again will download it again.",style="Hint.TLabel",wraplength=650).pack(anchor="w",pady=(4,10))
        tree=ttk.Treeview(storage,columns=("size","path"),show="headings",height=10,selectmode="extended")
        tree.heading("size",text="SIZE"); tree.heading("path",text="MODEL FILE")
        tree.column("size",width=90,anchor="e"); tree.column("path",width=500,anchor="w")
        tree.pack(fill="both",expand=True)
        status=ttk.Frame(storage); status.pack(fill="x",pady=(8,4))
        ttk.Label(status,textvariable=count_var,style="Tech.TLabel").pack(side="left")
        ttk.Label(status,textvariable=total_var,style="Status.TLabel").pack(side="right")
        ttk.Label(storage,textvariable=path_var,style="Hint.TLabel",wraplength=650).pack(anchor="w",pady=(2,8))
        def refresh_models():
            for item in tree.get_children():tree.delete(item)
            files=self._model_files(); total=sum(size for _,size in files)
            for path,size in files:tree.insert("","end",values=(self._format_bytes(size),path))
            count_var.set(f"{len(files)} LOCAL FILE{'S' if len(files)!=1 else ''}")
            total_var.set(f"TOTAL // {self._format_bytes(total)}")
            roots=self._model_roots(); existing=next((r for r in roots if os.path.isdir(r)),roots[0])
            path_var.set(f"MODEL LOCATION // {existing}")
        def selected_paths():return [tree.item(i,"values")[1] for i in tree.selection()]
        def remove_selected():
            paths=selected_paths()
            if not paths:return messagebox.showinfo(APP_NAME,"Select one or more model files first.",parent=win)
            total=sum(os.path.getsize(p) for p in paths if os.path.isfile(p))
            if not messagebox.askyesno(APP_NAME,f"Remove {len(paths)} selected model file(s)?\n\nThis will free approximately {self._format_bytes(total)}. The model will download again if used later.",parent=win):return
            self.rembg_sessions.clear()
            failed=[]
            for path in paths:
                try:
                    if os.path.isdir(path):shutil.rmtree(path)
                    elif os.path.exists(path):os.remove(path)
                except OSError as exc:failed.append(f"{path}: {exc}")
            refresh_models(); self.refresh_isolation_status()
            if failed:messagebox.showerror(APP_NAME,"Some files could not be removed:\n\n"+"\n".join(failed),parent=win)
        def remove_all():
            files=self._model_files()
            if not files:return messagebox.showinfo(APP_NAME,"No downloaded model files were found.",parent=win)
            total=sum(size for _,size in files)
            if not messagebox.askyesno(APP_NAME,f"Remove ALL downloaded model files?\n\nThis will free approximately {self._format_bytes(total)}. Models will download again when used.",parent=win):return
            self.rembg_sessions.clear(); failed=[]
            for path,_ in files:
                try:os.remove(path)
                except OSError as exc:failed.append(f"{path}: {exc}")
            refresh_models(); self.refresh_isolation_status()
            if failed:messagebox.showerror(APP_NAME,"Some files could not be removed:\n\n"+"\n".join(failed),parent=win)
        buttons=ttk.Frame(storage); buttons.pack(fill="x")
        ttk.Button(buttons,text="OPEN MODEL FOLDER",command=lambda:self._open_folder(next((r for r in self._model_roots() if os.path.isdir(r)),self._model_roots()[0]))).pack(side="left")
        ttk.Button(buttons,text="COPY PATH",command=lambda:self._copy_text(next((r for r in self._model_roots() if os.path.isdir(r)),self._model_roots()[0]))).pack(side="left",padx=5)
        ttk.Button(buttons,text="REFRESH",command=refresh_models).pack(side="left")
        ttk.Button(buttons,text="REMOVE ALL",command=remove_all).pack(side="right")
        ttk.Button(buttons,text="REMOVE SELECTED",command=remove_selected).pack(side="right",padx=5)
        about_text=("GoFit is a compact Windows image-composition utility built around fitting, moving, masking and escaping the ordinary rectangle.\n\n"
                    "Subject Isolation uses rembg and ONNX Runtime. Processing occurs locally. Model files are downloaded separately on first use and can be inspected or removed from the AI Model Storage tab.\n\n"
                    "PROTOTYPE is the project family and catalog identity, not a statement of software maturity.\n\n"
                    f"GoFit // PROTOTYPE 0003 // BUILD {BUILD_VERSION}")
        ttk.Label(about,text=about_text,justify="left",wraplength=650).pack(anchor="nw")
        ttk.Button(about,text="OPEN AI MODEL STORAGE",command=lambda:book.select(storage)).pack(anchor="w",pady=(14,0))
        refresh_models(); book.select(initial_tab)

    def control(self,parent,name,lo,hi,value,suffix,step):
        top=ttk.Frame(parent); top.pack(fill="x",pady=(6,0)); ttk.Label(top,text=name).pack(side="left")
        var=tk.DoubleVar(value=value); sv=tk.StringVar(value=str(value))
        ent=ttk.Spinbox(top,from_=lo,to=hi,increment=step,textvariable=sv,width=8); ent.pack(side="right"); ttk.Label(top,text=suffix).pack(side="right")
        scale=ttk.Scale(parent,from_=lo,to=hi,variable=var,command=lambda _=None:self._slider_changed(var,sv)); scale.pack(fill="x")
        def typed(_=None):
            try: v=max(lo,min(hi,float(sv.get()))); var.set(v); sv.set(self._fmt(v)); self.schedule_preview()
            except ValueError: pass
        ent.bind("<Return>",typed); ent.bind("<FocusOut>",typed); ent.bind("<<Increment>>",typed); ent.bind("<<Decrement>>",typed)
        var._display=sv; return var

    def _sync_tool_scrollregion(self,event=None):
        self.tool_canvas.configure(scrollregion=self.tool_canvas.bbox("all"))

    def _sync_tool_width(self,event):
        # Inner controls follow the available sidebar width rather than forcing horizontal scrolling.
        self.tool_canvas.itemconfigure(self._tool_window,width=event.width)

    def _tool_mousewheel(self,event):
        self.tool_canvas.yview_scroll(int(-1*(event.delta/120)),"units")
        return "break"

    def _toggle_section(self,section,attr,button):
        expanded=getattr(self,attr)
        if not hasattr(self,"_section_pack_after"):
            self._section_pack_after={}
        key=str(section)
        if expanded:
            # Record the widget immediately preceding this section before hiding it.
            siblings=list(section.master.pack_slaves())
            try:
                idx=siblings.index(section); self._section_pack_after[key]=siblings[idx-1] if idx>0 else None
            except Exception:
                self._section_pack_after[key]=None
            section.pack_forget(); button.configure(text="▶"); setattr(self,attr,False)
        else:
            prev=self._section_pack_after.get(key)
            try:
                if prev is not None and prev.winfo_exists():section.pack(fill="x",after=prev)
                else:section.pack(fill="x")
            except Exception:section.pack(fill="x")
            button.configure(text="▼"); setattr(self,attr,True)
        self._sync_tool_scrollregion()

    def _center_layers_rail_title(self,event=None):
        if hasattr(self,"layers_rail_canvas"):self.layers_rail_canvas.coords(self.layers_rail_text,max(1,self.layers_rail_canvas.winfo_width()/2),max(1,self.layers_rail_canvas.winfo_height()/2))

    def toggle_layers_panel(self):
        self.layers_collapsed=not self.layers_collapsed
        if self.layers_collapsed:
            self.layers_panel.grid_remove(); self.layers_rail.grid()
        else:
            self.layers_rail.grid_remove(); self.layers_panel.grid()
        self.after_idle(lambda:self.schedule_preview(60) if self.source else None)

    def copy_source_folder(self):
        if not self.source_path:return
        folder=os.path.dirname(os.path.abspath(self.source_path)); self.clipboard_clear(); self.clipboard_append(folder); self.update()

    def hide_source_path_popup(self):
        if self._path_popup_hide_job:
            try:self.after_cancel(self._path_popup_hide_job)
            except Exception:pass
            self._path_popup_hide_job=None
        if self._path_popup:
            try:self._path_popup.destroy()
            except Exception:pass
            self._path_popup=None

    def schedule_hide_source_path_popup(self,event=None):
        if self._path_popup_hide_job:
            try:self.after_cancel(self._path_popup_hide_job)
            except Exception:pass
        self._path_popup_hide_job=self.after(220,self.hide_source_path_popup)

    def show_source_path_popup(self,event=None):
        if not self.source_path:return
        self.hide_source_path_popup(); folder=os.path.dirname(os.path.abspath(self.source_path))
        pop=tk.Toplevel(self); self._path_popup=pop; pop.overrideredirect(True); pop.attributes("-topmost",True)
        body=ttk.Frame(pop,padding=8); body.pack(fill="both",expand=True); ttk.Label(body,text="SOURCE FOLDER",font=("Consolas",8,"bold")).pack(anchor="w")
        ttk.Label(body,text=folder,style="Tech.TLabel",wraplength=460).pack(anchor="w",pady=(3,6))
        ttk.Button(body,text="COPY FOLDER PATH",command=self.copy_source_folder).pack(anchor="e")
        pop.update_idletasks(); x=self.source_name_label.winfo_rootx(); y=self.source_name_label.winfo_rooty()-pop.winfo_reqheight()-5; pop.geometry(f"+{x}+{max(0,y)}")
        pop.bind("<Enter>",lambda e:self.after_cancel(self._path_popup_hide_job) if self._path_popup_hide_job else None); pop.bind("<Leave>",self.schedule_hide_source_path_popup)

    def update_tech_status(self):
        if not hasattr(self,"tech_status"):return
        if self.source:
            w,h=self.source.size; mode=self.source.mode; bit_map={"1":"1-bit","L":"8-bit","P":"8-bit","RGB":"8-bit/ch","RGBA":"8-bit/ch","CMYK":"8-bit/ch","I;16":"16-bit"}; bits=bit_map.get(mode,mode); size_text=""
            if self.source_path and os.path.exists(self.source_path):
                n=os.path.getsize(self.source_path); size_text=(f"{n/1024/1024:.1f} MB" if n>=1024*1024 else f"{n/1024:.0f} KB")
            name=os.path.basename(self.source_path) if self.source_path else "source"; self.source_name_status.set(name)
            source=f" · {w}×{h} · {mode} · {bits}" + (f" · {size_text}" if size_text else "")
        else:self.source_name_status.set("—"); source=""
        ow,oh=self.target; ratio=self.ratio.get() if hasattr(self,"ratio") else "—"; self.tech_status.set(f"{source}   ·   OUTPUT: {ow}×{oh} · {ratio} · PNG")

    def toggle_guides_collapse(self):self._toggle_section(self.guides_section,"guides_expanded",self.guides_disclosure)
    def toggle_isolation_collapse(self):
        if self.isolation_expanded:
            self.isolation_section.pack_forget(); self.isolation_disclosure.configure(text="▶"); self.isolation_expanded=False
        else:
            # Always reopen immediately after the experimental heading.
            self.isolation_section.pack(fill="x",after=self.ai_card); self.isolation_disclosure.configure(text="▼"); self.isolation_expanded=True
            self.refresh_isolation_status()
        self._sync_tool_scrollregion()
    def update_edit_status(self):
        if not hasattr(self,"edit_status"):return
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():
            mode=self.mask_repair_mode.get().upper() if hasattr(self,"mask_repair_mode") else "REPAIR"
            self.edit_status.set(f"EDITING: AI MASK // {mode}")
            self.control_status.set("Left-drag Paint · Alt Reverse · Wheel Brush · Shift+Wheel Fine · Ctrl+Wheel Zoom · Middle / Space+drag Pan · Right-drag Rotate Tip")
        elif self.glyph_enabled.get() and getattr(self,"mask_layers",None):
            name=self.mask_layers[self.active_layer].get("name",f"Mask {self.active_layer+1:02d}") if self.active_layer<len(self.mask_layers) else f"Mask {self.active_layer+1:02d}"
            self.edit_status.set(f"EDITING: {name.upper()}"); self.control_status.set("Left-drag Move · Shift Axis-lock · Wheel Scale · Right-drag Rotate · Alt = Image")
        else:
            self.edit_status.set("EDITING: IMAGE"); self.control_status.set("Left-drag Move · Shift Axis-lock · Wheel Zoom · Right-drag Rotate · Ctrl+right Perspective · Ctrl+Alt+right 3D Turn")

    def toggle_bg_collapse(self):self._toggle_section(self.bg_section,"bg_expanded",self.bg_disclosure)
    def toggle_image_collapse(self):self._toggle_section(self.image_section,"image_expanded",self.image_disclosure)

    def _typing_widget(self):
        w=self.focus_get(); return isinstance(w,(tk.Entry,ttk.Entry,ttk.Spinbox,ttk.Combobox))
    def shortcut_undo(self,e=None):
        if self._typing_widget():return
        self.undo(); return "break"
    def shortcut_redo(self,e=None):
        if self._typing_widget():return
        self.redo(); return "break"
    def shortcut_duplicate(self,e=None):
        if self._typing_widget():return
        if self.glyph_enabled.get():self.duplicate_layer()
        return "break"
    def shortcut_delete(self,e=None):
        if self._typing_widget():return
        if self.glyph_enabled.get():self.delete_layer()
        return "break"
    def shortcut_nudge(self,e,dx,dy,amount):
        if self._typing_widget():return
        if self.glyph_enabled.get():
            self.xpos.set(max(-200,min(300,self.xpos.get()+dx*amount/10))); self.ypos.set(max(-200,min(300,self.ypos.get()+dy*amount/10))); self._sync_display(self.xpos); self._sync_display(self.ypos)
        else:
            self.image_x.set(max(-200,min(300,self.image_x.get()+dx*amount/10))); self.image_y.set(max(-200,min(300,self.image_y.get()+dy*amount/10))); self._sync_display(self.image_x); self._sync_display(self.image_y)
        self.schedule_preview(0); self.checkpoint(); return "break"
    def shortcut_reset_mask(self,e=None):
        if self._typing_widget():return
        if self.glyph_enabled.get():self.reset_controls()
        return "break"
    def shortcut_reset_image(self,e=None):
        if self._typing_widget():return
        self.reset_image_transform(); return "break"

    def apply_default_workspace(self):
        # Quiet workstation startup. Hiding sections must not disturb their pack order.
        self.glyph_enabled.set(False)
        self._set_glyph_children_state(False)
        self._finish_glyph_visibility(False)

        for expanded_attr,section,button in [
            ("image_expanded","image_section","image_disclosure"),
            ("bg_expanded","bg_section","bg_disclosure"),
            ("guides_expanded","guides_section","guides_disclosure")]:
            try:
                if getattr(self,expanded_attr,False):
                    sec=getattr(self,section); btn=getattr(self,button)
                    siblings=list(sec.master.pack_slaves())
                    idx=siblings.index(sec)
                    if not hasattr(self,"_section_pack_after"):self._section_pack_after={}
                    self._section_pack_after[str(sec)]=siblings[idx-1] if idx>0 else None
                    sec.pack_forget(); btn.configure(text="▶"); setattr(self,expanded_attr,False)
            except Exception:
                pass

        # Experimental isolation remains collapsed but operable.
        self.isolation_expanded=False
        try:self.isolation_section.pack_forget(); self.isolation_disclosure.configure(text="▶")
        except Exception:pass

        if not self.layers_collapsed:self.toggle_layers_panel()
        self.update_edit_status(); self.update_history_buttons(); self._sync_tool_scrollregion()

    def apply_theme(self):
        dark=self.dark_mode.get()
        # Warm salmon balances the mint/cyan technical palette in both themes.
        window_bg="#0c1017" if dark else "#cfc3ad"
        panel="#171d28" if dark else "#e8d9bd"
        section="#202838" if dark else "#dcc8a8"
        field="#0d121a" if dark else "#f7eedc"
        fg="#f5efdf" if dark else "#211f1c"
        muted="#aab4c2" if dark else "#625b50"
        mint="#62e6c8"
        salmon="#ff9b8f"
        salmon_hot="#ff8295"
        black="#111217"

        self.configure(bg=window_bg)
        style=ttk.Style(self); style.theme_use("clam")
        style.configure(".",background=panel,foreground=fg,font=("Consolas",9))
        style.configure("TFrame",background=panel)
        style.configure("TLabel",background=panel,foreground=fg)
        style.configure("Title.TLabel",background=panel,foreground=mint,font=("Consolas",17,"bold"))
        style.configure("TNotebook",background=panel,bordercolor=mint)
        style.configure("TNotebook.Tab",background=section,foreground=fg,padding=(10,6))
        style.map("TNotebook.Tab",background=[("selected",salmon),("active",mint)],foreground=[("selected",black),("active",black)])
        style.configure("Treeview",background=field,fieldbackground=field,foreground=fg,rowheight=24,bordercolor=mint)
        style.map("Treeview",background=[("selected",salmon_hot)],foreground=[("selected",black)])
        style.configure("Treeview.Heading",background=section,foreground=mint,font=("Consolas",9,"bold"))
        style.configure("Hint.TLabel",background=panel,foreground=muted,font=("Consolas",8))
        style.configure("Status.TLabel",background=panel,foreground=salmon,font=("Consolas",9,"bold"))
        style.configure("Tech.TLabel",background=panel,foreground=mint,font=("Consolas",8))
        style.configure("SourceLink.TLabel",background=panel,foreground=salmon,font=("Consolas",8,"underline"))
        if hasattr(self,"layers_rail_canvas"):
            self.layers_rail_canvas.configure(bg=panel); self.layers_rail_canvas.itemconfigure(self.layers_rail_text,fill=mint)
        style.configure("TSeparator",background=salmon)
        # Scrollbar follows the same warm hover language as active controls.
        style.configure("Warm.Vertical.TScrollbar",background=section,troughcolor=panel,bordercolor=panel,arrowcolor=mint,darkcolor=section,lightcolor=section)
        style.map("Warm.Vertical.TScrollbar",background=[("active",salmon_hot)],arrowcolor=[("active",black)],darkcolor=[("active",salmon_hot)],lightcolor=[("active",salmon_hot)])
        style.configure("TButton",background=section,foreground=fg,bordercolor=mint,lightcolor=mint,darkcolor=mint,padding=6)
        style.map("TButton",background=[("active",salmon_hot)],foreground=[("active",black)])
        style.configure("TMenubutton",background=section,foreground=fg,arrowcolor="#ffffff" if dark else fg,bordercolor=mint,lightcolor=mint,darkcolor=mint,padding=(8,4))
        style.map("TMenubutton",background=[("active",salmon_hot),("pressed",mint)],foreground=[("active",black),("pressed",black)],arrowcolor=[("active",black),("pressed",black)])
        style.configure("TCheckbutton",background=panel,foreground=fg,indicatorbackground=field,indicatorforeground=mint,padding=2)
        # Explicit disabled palette avoids Windows/clam painting disabled glyph controls as pale highlighted blocks.
        disabled_bg="#111722" if dark else "#d4c7b1"; disabled_fg="#596272" if dark else "#8a8072"
        style.map("TLabel",foreground=[("disabled",disabled_fg)],background=[("disabled",panel)])
        style.map("TButton",foreground=[("disabled",disabled_fg)],background=[("disabled",disabled_bg)])
        style.map("TCheckbutton",foreground=[("disabled",disabled_fg)],background=[("disabled",panel)])
        style.map("TScale",background=[("disabled",panel)],troughcolor=[("disabled",disabled_bg)])
        style.map("TSpinbox",foreground=[("disabled",disabled_fg)],fieldbackground=[("disabled",disabled_bg)],background=[("disabled",disabled_bg)])
        style.map("TEntry",foreground=[("disabled",disabled_fg)],fieldbackground=[("disabled",disabled_bg)])
        style.map("TCheckbutton",background=[("active",salmon)],foreground=[("active",black)])
        style.configure("TRadiobutton",background=panel,foreground=fg,indicatorbackground=field,indicatorforeground=mint,padding=2)
        style.map("TRadiobutton",background=[("active",salmon)],foreground=[("active",black)])
        style.configure("TScale",background=panel,troughcolor=section,sliderrelief="flat")
        style.map("TScale",background=[("active",salmon_hot)])
        style.configure("TSpinbox",fieldbackground=field,foreground=fg,insertcolor=fg,arrowcolor=mint,bordercolor="#8b7c69" if not dark else "#364156")
        style.map("TSpinbox",fieldbackground=[("focus",salmon)],foreground=[("focus",black)],arrowcolor=[("active",salmon_hot)])
        # Plain text entries (including Glyph) now match the numeric input fields.
        style.configure("TEntry",fieldbackground=field,foreground=fg,insertcolor=fg,bordercolor="#8b7c69" if not dark else "#364156",padding=2)
        style.configure("TCombobox",fieldbackground=field,background=section,foreground=fg,arrowcolor=mint)
        style.map("TCombobox",fieldbackground=[("readonly",field)],background=[("active",salmon)],foreground=[("active",black)])
        style.map("TEntry",fieldbackground=[("focus",salmon)],foreground=[("focus",black)],bordercolor=[("focus",salmon_hot)])
        if hasattr(self,"ai_card"):
            self.ai_card.configure(bg=panel,highlightbackground=mint)
            self.isolation_heading.configure(bg=panel,fg=mint)
            self.ai_card_subtitle.configure(bg=panel,fg=muted)
            for child in self.ai_card.winfo_children():
                if isinstance(child,tk.Frame):child.configure(bg=panel)
        if hasattr(self,"tool_canvas"):
            self.tool_canvas.configure(bg=panel)
        if hasattr(self,"layer_list"):
            self.layer_list.configure(bg=field,fg=fg,selectbackground=salmon_hot,selectforeground=black,highlightbackground=mint,highlightcolor=mint)
        if hasattr(self,"canvas"):
            self.canvas.configure(bg="#070a10" if dark else "#b8ad9a")
        if hasattr(self,"shortcut_menu"):
            self.shortcut_menu.configure(
                background=panel,
                foreground=fg,
                activebackground=salmon_hot,
                activeforeground="#000000",
                disabledforeground=fg,
                relief="flat",
                borderwidth=1,
            )
        if self.source:self.schedule_preview(0)

    def capture_mask_layer(self,name=None,combine=None):
        return {
            "name":name or f"Mask {len(self.mask_layers)+1:02d}","enabled":True,"combine":combine or "Add",
            "glyph":self.glyph,"font_path":self.font_path,"size":self.size.get(),"x":self.xpos.get(),"y":self.ypos.get(),
            "rotation":self.rotation.get(),"xstretch":self.xstretch.get(),"ystretch":self.ystretch.get(),
            "opacity":self.glyph_visibility.get(),"reveal":self.glyph_reveal.get(),"reveal_direction":self.reveal_direction.get(),
            "invert":self.invert.get(),"border_width":self.border_width.get(),"border_style":self.border_style.get(),
            "border_placement":self.border_placement.get(),"border_color":self.border_color,"decoration_glyph":self.decoration_glyph.get(),
            "repeat_size":self.repeat_size.get(),"repeat_spacing":self.repeat_spacing.get(),
            "copy_layout":self.copy_layout.get(),"copy_count":self.copy_count.get(),"copy_columns":self.copy_columns.get(),
            "copy_dx":self.copy_x_spacing.get(),"copy_dy":self.copy_y_spacing.get(),"copy_scale":self.copy_scale_step.get(),"copy_rotation":self.copy_rotation_step.get()}

    def apply_mask_layer(self,m):
        self.glyph=m["glyph"]; self.glyph_var.set(self.glyph); self.font_path=m.get("font_path")
        if self.font_path:self.font_label.configure(text=os.path.basename(self.font_path))
        pairs=[(self.size,m["size"]),(self.xpos,m["x"]),(self.ypos,m["y"]),(self.rotation,m["rotation"]),(self.xstretch,m["xstretch"]),(self.ystretch,m["ystretch"]),(self.glyph_visibility,m["opacity"]),(self.glyph_reveal,m["reveal"]),(self.border_width,m["border_width"]),(self.repeat_size,m["repeat_size"]),(self.repeat_spacing,m["repeat_spacing"]),(self.copy_count,m["copy_count"]),(self.copy_columns,m["copy_columns"]),(self.copy_x_spacing,m["copy_dx"]),(self.copy_y_spacing,m["copy_dy"]),(self.copy_scale_step,m["copy_scale"]),(self.copy_rotation_step,m["copy_rotation"])]
        for var,val in pairs:var.set(val); self._sync_display(var)
        self.reveal_direction.set(m["reveal_direction"]); self.invert.set(m["invert"]); self.border_style.set(m["border_style"]); self.border_placement.set(m["border_placement"]); self.border_color=m["border_color"]; self.decoration_glyph.set(m["decoration_glyph"]); self.copy_layout.set(m["copy_layout"]); self.layer_combine.set(m.get("combine","Add"))

    def sync_active_layer(self):
        if self._layer_rendering or not self.mask_layers:return
        old=self.mask_layers[self.active_layer]; self.mask_layers[self.active_layer]=self.capture_mask_layer(old["name"],old.get("combine","Add")); self.mask_layers[self.active_layer]["enabled"]=old.get("enabled",True)

    def refresh_layer_list(self):
        if not hasattr(self,"layer_list"):return
        self.layer_list.delete(0,"end")
        for i,m in enumerate(reversed(self.mask_layers)):
            real=len(self.mask_layers)-1-i; mark="☑" if m.get("enabled",True) else "☐"; self.layer_list.insert("end",f"{mark}  {m['name']}   {m['glyph']}   [{m.get('combine','Add')}]")
        display=len(self.mask_layers)-1-self.active_layer
        if self.mask_layers:self.layer_list.selection_set(display); self.layer_list.activate(display)
        self.layer_status.configure(text=f"MASK {self.active_layer+1} / {len(self.mask_layers)}")

    def select_layer(self,event=None):
        sel=self.layer_list.curselection()
        if not sel:return
        self.sync_active_layer(); self.active_layer=len(self.mask_layers)-1-sel[0]; self.apply_mask_layer(self.mask_layers[self.active_layer]); self.update_edit_status(); self.schedule_preview(0); self.refresh_layer_list()

    def new_layer(self):
        self.sync_active_layer(); n=len(self.mask_layers)+1; m=self.capture_mask_layer(f"Mask {n:02d}","Add"); m.update({"x":50,"y":50,"rotation":0,"copy_layout":"Single","copy_count":1}); self.mask_layers.append(m); self.active_layer=len(self.mask_layers)-1; self.apply_mask_layer(m); self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def duplicate_layer(self):
        import copy
        self.sync_active_layer(); m=copy.deepcopy(self.mask_layers[self.active_layer]); m["name"]=f"Mask {len(self.mask_layers)+1:02d}"; m["x"]+=3; m["y"]+=3; self.mask_layers.append(m); self.active_layer=len(self.mask_layers)-1; self.apply_mask_layer(m); self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def delete_layer(self):
        if len(self.mask_layers)<=1:return
        del self.mask_layers[self.active_layer]; self.active_layer=min(self.active_layer,len(self.mask_layers)-1); self.apply_mask_layer(self.mask_layers[self.active_layer]); self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def move_layer(self,delta):
        self.sync_active_layer(); j=self.active_layer+delta
        if not 0<=j<len(self.mask_layers):return
        self.mask_layers[self.active_layer],self.mask_layers[j]=self.mask_layers[j],self.mask_layers[self.active_layer]; self.active_layer=j; self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def toggle_layer_visibility(self):
        if not self.mask_layers:return
        self.sync_active_layer(); m=self.mask_layers[self.active_layer]; m["enabled"]=not m.get("enabled",True); self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def rename_layer(self,event=None):
        if not self.mask_layers:return
        m=self.mask_layers[self.active_layer]
        win=tk.Toplevel(self); win.title("Rename Mask Layer"); win.transient(self); win.resizable(False,False)
        body=ttk.Frame(win,padding=12); body.pack(fill="both",expand=True); ttk.Label(body,text="Layer name").pack(anchor="w")
        var=tk.StringVar(value=m.get("name","Mask")); ent=ttk.Entry(body,textvariable=var,width=28); ent.pack(fill="x",pady=(4,8)); ent.focus_set(); ent.selection_range(0,"end")
        def save(*_):
            name=var.get().strip()[:40]
            if name:m["name"]=name; self.refresh_layer_list(); self.update_edit_status(); self.checkpoint()
            win.destroy()
        ttk.Button(body,text="RENAME",command=save).pack(fill="x"); ent.bind("<Return>",save); win.bind("<Escape>",lambda e:win.destroy())

    def convert_copies_to_layers(self):
        if not self.mask_layers:return
        self.sync_active_layer(); src=self.mask_layers[self.active_layer]
        transforms=self.copy_transforms()
        if len(transforms)<=1:return
        import copy
        insert_at=self.active_layer; generated=[]
        base_size=src.get("size",self.size.get()); base_rot=src.get("rotation",self.rotation.get()); base_x=src.get("x",self.xpos.get()); base_y=src.get("y",self.ypos.get())
        for i,(dx,dy,scale_step,rot_step) in enumerate(transforms):
            m=copy.deepcopy(src); m["name"]=f"{src.get('name','Mask')} {i+1:02d}"; m["x"]=base_x+dx; m["y"]=base_y+dy; m["size"]=max(1,base_size+scale_step); m["rotation"]=base_rot+rot_step; m["copy_layout"]="Single"; m["copy_count"]=1; m["copy_scale"]=0; m["copy_rotation"]=0; generated.append(m)
        self.mask_layers[insert_at:insert_at+1]=generated; self.active_layer=insert_at; self.apply_mask_layer(self.mask_layers[self.active_layer]); self.refresh_layer_list(); self.update_edit_status(); self.schedule_preview(0); self.checkpoint()

    def change_layer_combine(self,event=None):
        if not self.mask_layers:return
        self.mask_layers[self.active_layer]["combine"]=self.layer_combine.get(); self.refresh_layer_list(); self.schedule_preview(0); self.checkpoint()

    def capture_state(self):
        return (self.ratio.get() if hasattr(self,"ratio") else "16:9", self.bg, self.glyph, self.font_path,
                round(self.size.get(),3),round(self.xpos.get(),3),round(self.ypos.get(),3),round(self.rotation.get(),3),
                round(self.xstretch.get(),3),round(self.ystretch.get(),3),self.invert.get(),self.show_outline.get(),self.show_mask.get(),
                self.bg_mode.get(),round(self.blur_radius.get(),2),round(self.bg_darkness.get(),2),round(self.bg_zoom.get(),2),self.glyph_enabled.get(),self.bg2,self.gradient_direction.get(),round(self.glyph_visibility.get(),2),round(self.border_width.get(),2),self.border_color,round(self.glyph_reveal.get(),2),self.reveal_direction.get(),self.border_style.get(),round(self.repeat_size.get(),2),round(self.repeat_spacing.get(),2),self.border_placement.get(),self.decoration_glyph.get(),self.foreground_mode.get(),self.copy_layout.get(),round(self.copy_count.get(),2),round(self.copy_columns.get(),2),round(self.copy_x_spacing.get(),2),round(self.copy_y_spacing.get(),2),round(self.copy_scale_step.get(),2),round(self.copy_rotation_step.get(),2),round(self.image_zoom.get(),2),round(self.image_x.get(),2),round(self.image_y.get(),2),round(self.image_rotation.get(),2),round(self.image_skew_x.get(),2),round(self.image_skew_y.get(),2),round(self.image_turn_x.get(),2),round(self.image_turn_y.get(),2),self.show_image_bounds.get(),
                copy.deepcopy(getattr(self,"mask_layers",[])),getattr(self,"active_layer",0))
    def checkpoint(self):
        if self._restoring:return
        st=self.capture_state()
        if self._last_state is not None and st!=self._last_state:
            self.undo_stack.append(self._last_state); self.undo_stack=self.undo_stack[-100:]; self.redo_stack.clear()
        self._last_state=st; self.update_history_buttons()
    def restore_state(self,st):
        self._restoring=True
        ratio,bg,glyph,fontp,sz,x,y,rot,xs,ys,inv,outl,sm,bgmode,blur,darken,bgzoom,glyphon,bg2,graddir,gvis,bwidth,bcolor,greveal,revealdir,bstyle,rsize,rspacing,bplace,dglyph,fgmode,copylayout,copycount,copycols,copydx,copydy,copyscale,copyrot,imgzoom,imgx,imgy,imgrot,imgskewx,imgskewy,imgturnx,imgturny,showimgbounds,*history_tail=st
        saved_layers,saved_active=(history_tail if len(history_tail)==2 else (None,0))
        self.ratio.set(ratio); self.target=PRESETS[ratio]; self.bg=bg; self.glyph=glyph; self.glyph_var.set(glyph); self.font_path=fontp
        if fontp:self.font_label.configure(text=os.path.basename(fontp))
        for var,val in [(self.size,sz),(self.xpos,x),(self.ypos,y),(self.rotation,rot),(self.xstretch,xs),(self.ystretch,ys)]: var.set(val); self._sync_display(var)
        self.invert.set(inv); self.show_outline.set(outl); self.show_mask.set(sm); self.bg_mode.set(bgmode); self.glyph_enabled.set(glyphon); self.bg2=bg2; self.gradient_direction.set(graddir); self.border_color=bcolor; self.reveal_direction.set(revealdir); self.border_style.set(bstyle); self.border_placement.set(bplace); self.decoration_glyph.set(dglyph); self.foreground_mode.set(fgmode); self.copy_layout.set(copylayout)
        for var,val in [(self.blur_radius,blur),(self.bg_darkness,darken),(self.bg_zoom,bgzoom),(self.glyph_visibility,gvis),(self.border_width,bwidth),(self.glyph_reveal,greveal),(self.repeat_size,rsize),(self.repeat_spacing,rspacing),(self.copy_count,copycount),(self.copy_columns,copycols),(self.copy_x_spacing,copydx),(self.copy_y_spacing,copydy),(self.copy_scale_step,copyscale),(self.copy_rotation_step,copyrot),(self.image_zoom,imgzoom),(self.image_x,imgx),(self.image_y,imgy),(self.image_rotation,imgrot),(self.image_skew_x,imgskewx),(self.image_skew_y,imgskewy),(self.image_turn_x,imgturnx),(self.image_turn_y,imgturny)]:var.set(val); self._sync_display(var)
        self.show_image_bounds.set(showimgbounds)
        if saved_layers is not None:
            self.mask_layers=copy.deepcopy(saved_layers)
            self.active_layer=max(0,min(saved_active,len(self.mask_layers)-1)) if self.mask_layers else 0
            if self.mask_layers:
                self.apply_mask_layer(self.mask_layers[self.active_layer])
                self.refresh_layer_list()
        self._restoring=False; self._last_state=st; self.toggle_glyph_section(); self.schedule_preview(0); self.update_history_buttons()
    def undo(self):
        if not self.undo_stack:return
        cur=self.capture_state(); st=self.undo_stack.pop(); self.redo_stack.append(cur); self.restore_state(st)
    def redo(self):
        if not self.redo_stack:return
        cur=self.capture_state(); st=self.redo_stack.pop(); self.undo_stack.append(cur); self.restore_state(st)
    def update_history_buttons(self):
        if hasattr(self,"undo_btn"): self.undo_btn.configure(state="normal" if self.undo_stack else "disabled"); self.redo_btn.configure(state="normal" if self.redo_stack else "disabled")

    def _fmt(self,v): return str(int(round(v))) if abs(v-round(v))<0.001 else f"{v:.1f}"
    def _slider_changed(self,var,sv): sv.set(self._fmt(var.get())); self.schedule_preview()
    def _on_resize(self,e):
        if e.widget is self and self.source: self.schedule_preview(120)
    def schedule_preview(self,delay=45):
        if not self._layer_rendering:self.sync_active_layer()
        if not self.source:return
        if self._preview_job:self.after_cancel(self._preview_job)
        self._preview_job=self.after(delay,self.refresh_preview)

    def _selected_rembg_model(self):
        return {
            "Fast Draft":"u2netp",
            "Everyday / General":"u2net",
            "Balanced / General":"isnet-general-use",
            "Best Quality":"birefnet-general",
            "Portrait":"birefnet-portrait",
            "Illustration":"isnet-anime",
        }.get(self.isolation_model.get(),"isnet-general-use")

    def _rembg_available(self):
        return self._ai_module_state=="ready"

    def _start_ai_module_check(self):
        def worker():
            try:
                import rembg
                state,error="ready",None
            except Exception as exc:
                state,error="missing",str(exc)
            self.after(0,lambda:self._finish_ai_module_check(state,error))
        threading.Thread(target=worker,daemon=True).start()

    def _finish_ai_module_check(self,state,error):
        self._ai_module_state=state; self._ai_module_error=error
        self.refresh_isolation_status()

    def refresh_isolation_status(self):
        if not hasattr(self,"isolation_status"):return
        if self.isolation_running:
            self.isolation_status.set("NEURAL SEGMENTATION ACTIVE // 解析中 // PLEASE HOLD")
        elif self._ai_module_state=="checking":
            self.isolation_status.set("MODULE STATUS // CHECKING IN BACKGROUND")
        elif not self._rembg_available():
            self.isolation_status.set('MODULE STATUS // NOT INSTALLED // pip install "rembg[cpu]"')
        elif not self.source:
            self.isolation_status.set("MODULE READY // OPEN AN IMAGE")
        elif self.source_original is not None and self.source is not self.source_original:
            self.isolation_status.set("SUBJECT ISOLATION ACTIVE // ORIGINAL RETAINED")
        else:
            self.isolation_status.set(f"MODULE READY // {self._selected_rembg_model()}")

    def isolate_subject(self):
        if self.isolation_running:
            return
        if not self.source:
            messagebox.showinfo(APP_NAME, "Open an image before starting subject isolation.")
            return
        if self._ai_module_state=="checking":
            messagebox.showinfo(APP_NAME,"The local AI module is still starting. Please try again in a moment.")
            return
        if not self._rembg_available():
            messagebox.showinfo(
                APP_NAME,
                "Experimental Subject Isolation is optional.\n\n"
                "Install it in the active environment with:\n\n"
                "py -m pip install \"rembg[cpu]\""
            )
            self.refresh_isolation_status()
            return

        if self.source_original is None:
            self.source_original = self.source.copy()

        model = self._selected_rembg_model()
        if not self._selected_model_is_downloaded():
            proceed=messagebox.askyesno(
                APP_NAME,
                f"The AI model '{model}' is not currently stored on this computer.\n\n"
                "GoFit will download a separate model file before subject isolation begins. "
                "Some models are large and may require substantial disk space.\n\n"
                "You can inspect or remove downloaded models later from ? HELP > AI MODEL STORAGE.\n\n"
                "Download and continue?"
            )
            if not proceed:return
        refine = self.isolation_refine.get()
        clean = self.isolation_clean.get()
        decon = self.isolation_decontaminate.get()
        self.isolation_running = True
        self.isolate_btn.configure(state="disabled")
        self.refresh_isolation_status()
        base = self.source_original.copy()

        def worker():
            try:
                from rembg import remove, new_session
                session = self.rembg_sessions.get(model)
                if session is None:
                    session = new_session(model)
                    self.rembg_sessions[model] = session

                kwargs = {"session": session, "alpha_matting": refine, "post_process_mask": clean}
                if decon:
                    kwargs["color_decontamination"] = True

                try:
                    result = remove(base, **kwargs)
                except TypeError:
                    # Compatibility fallback for rembg releases without this keyword.
                    kwargs.pop("color_decontamination", None)
                    try:result = remove(base, **kwargs)
                    except TypeError:
                        kwargs.pop("post_process_mask", None); result = remove(base, **kwargs)

                if not isinstance(result, Image.Image):
                    with Image.open(result) as opened:
                        result = opened.convert("RGBA")
                result = result.convert("RGBA")
                self.after(0, lambda: self._finish_subject_isolation(result, None))
            except Exception as exc:
                self.after(0, lambda e=exc: self._finish_subject_isolation(None, e))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_subject_isolation(self, result, error):
        self.isolation_running = False
        self.isolate_btn.configure(state="normal")
        if error is not None:
            self.refresh_isolation_status()
            messagebox.showerror(APP_NAME, f"Subject isolation failed:\n{error}")
            return

        self.source = result
        self.ai_subject_mask = result.getchannel("A").copy()
        self.ai_subject_mask_original = self.ai_subject_mask.copy(); self.mask_repair_undo.clear(); self.mask_repair_redo.clear()
        self.update_tech_status()
        self.schedule_preview(0)
        self.refresh_isolation_status()
        self.show_transform_hud("SUBJECT ISOLATED // ALPHA ACTIVE", 1100)

    def _repair_zoom_text(self):
        if hasattr(self,"repair_zoom_label"):self.repair_zoom_label.set(f"{self.repair_view_zoom*100:.0f}%")

    def repair_view_fit(self):
        self.repair_view_zoom=1.0; self.repair_view_pan=[0.0,0.0]; self._repair_zoom_text(); self.schedule_preview(0)

    def repair_zoom_button(self,factor):
        if not self.mask_repair_enabled.get():return
        self._repair_change_zoom(factor,None,None)

    def _repair_change_zoom(self,factor,mx=None,my=None):
        old=max(.25,min(16.0,self.repair_view_zoom)); new=max(.25,min(16.0,old*factor))
        if abs(new-old)<1e-9:return "break"
        rect=getattr(self,"_repair_image_rect",None); preview=getattr(self,"_preview_rect",None)
        if mx is None or my is None:
            if rect:mx=(rect[0]+rect[2])/2; my=(rect[1]+rect[3])/2
            elif preview:mx=(preview[0]+preview[2])/2; my=(preview[1]+preview[3])/2
        if rect and preview and mx is not None:
            rw=max(1,rect[2]-rect[0]); rh=max(1,rect[3]-rect[1])
            u=(mx-rect[0])/rw; v=(my-rect[1])/rh
            nw=rw*(new/old); nh=rh*(new/old)
            desired_l=mx-u*nw; desired_t=my-v*nh
            pw=preview[2]-preview[0]; ph=preview[3]-preview[1]
            self.repair_view_pan[0]=desired_l-(preview[0]+(pw-nw)/2)
            self.repair_view_pan[1]=desired_t-(preview[1]+(ph-nh)/2)
        self.repair_view_zoom=new; self._repair_zoom_text(); self.schedule_preview(0); return "break"

    def repair_view_wheel(self,event):
        return self._repair_change_zoom(1.18 if event.delta>0 else 1/1.18,event.x,event.y)

    def repair_pan_start(self,event):
        if not self.mask_repair_enabled.get():return
        self._repair_pan_last=(event.x,event.y); self.canvas.configure(cursor="fleur"); return "break"

    def repair_pan_move(self,event):
        if not self.mask_repair_enabled.get() or self._repair_pan_last is None:return "break"
        dx=event.x-self._repair_pan_last[0]; dy=event.y-self._repair_pan_last[1]; self._repair_pan_last=(event.x,event.y)
        self.repair_view_pan[0]+=dx; self.repair_view_pan[1]+=dy; self._repair_cursor=(event.x,event.y); self.schedule_preview(0); return "break"

    def repair_pan_end(self,event):
        self._repair_pan_last=None; self.canvas.configure(cursor=""); return "break"

    def repair_space_press(self,event):
        if self.mask_repair_enabled.get():self._repair_space_down=True; self.canvas.configure(cursor="fleur"); return "break"

    def repair_space_release(self,event):
        self._repair_space_down=False; self._repair_pan_last=None; self.canvas.configure(cursor=""); return "break"

    def toggle_mask_repair(self):
        if self.mask_repair_enabled.get() and not self._require_subject_mask():
            self.mask_repair_enabled.set(False); return
        self._repair_last=None; self._repair_cursor=None
        self._repair_zoom_text(); self.schedule_preview(0); self.update_edit_status()

    def _repair_source_point(self,event):
        # Repair coordinates must use the displayed source-image rectangle, not
        # the complete output canvas. This keeps cursor and paint aligned when
        # the source is letterboxed by ImageOps.contain().
        rect=getattr(self,"_repair_image_rect",None)
        if not rect or self.ai_subject_mask is None:return None
        l,t,r,b=rect
        if not (l<=event.x<=r and t<=event.y<=b):return None
        w,h=self.ai_subject_mask.size
        return ((event.x-l)/max(1,r-l)*w,(event.y-t)/max(1,b-t)*h)

    def _repair_stamp(self,size,shape,hardness,angle):
        d=max(1,int(round(size))); pad=max(4,int(d*.35)); side=d+pad*2
        hard=Image.new("L",(side,side),0); draw=ImageDraw.Draw(hard); box=(pad,pad,pad+d-1,pad+d-1)
        if shape=="Square":draw.rectangle(box,fill=255)
        elif shape in ("Curve In","Curve Out"):
            draw.ellipse(box,fill=255)
            offset=max(1,int(d*.42)); cut=(pad+offset,pad,pad+d-1+offset,pad+d-1)
            ImageDraw.Draw(hard).ellipse(cut,fill=0)
            if shape=="Curve Out":hard=ImageOps.mirror(hard)
        else:draw.ellipse(box,fill=255)
        softness=(100-max(0,min(100,hardness)))/100
        if softness>0:hard=hard.filter(ImageFilter.GaussianBlur(max(.5,d*.22*softness)))
        if abs(angle)>.01:hard=hard.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)
        return hard

    def _repair_stamp_cached(self,size,shape,hardness,angle,strength):
        key=(int(round(size)),shape,int(round(hardness)),int(round(angle)),int(round(strength)))
        stamp=self._repair_stamp_cache.get(key)
        if stamp is None:
            stamp=self._repair_stamp(size,shape,hardness,angle)
            if strength<100:stamp=stamp.point(lambda v:int(v*max(.01,min(1,strength/100))))
            self._repair_stamp_cache={key:stamp}
        return stamp

    def _schedule_repair_preview(self,delay=18):
        # Painting can generate dozens of mouse events per second. Coalesce them
        # into one display refresh instead of rebuilding the whole preview after every stamp.
        if self._repair_preview_job:
            try:self.after_cancel(self._repair_preview_job)
            except Exception:pass
        self._repair_preview_job=self.after(delay,self._flush_repair_preview)

    def _flush_repair_preview(self):
        self._repair_preview_job=None
        if self.source_original is not None and self.ai_subject_mask is not None:
            # Update source alpha once per display frame, not once per stamp.
            base=self.source_original.copy().convert("RGBA"); base.putalpha(self.ai_subject_mask); self.source=base
        self.schedule_preview(0)

    def _paint_repair_segment(self,p1,p2,reverse=False):
        if self.ai_subject_mask is None:return
        import math
        size=max(1,self.mask_repair_size.get()); distance=math.hypot(p2[0]-p1[0],p2[1]-p1[1]); step=max(1,size*.22); count=max(1,int(distance/step)+1)
        stamp=self._repair_stamp_cached(size,self.mask_repair_shape.get(),self.mask_repair_hardness.get(),self.mask_repair_angle.get(),self.mask_repair_strength.get())
        mode=self.mask_repair_mode.get()
        if reverse:mode="Restore" if mode=="Erase" else "Erase"
        mw,mh=self.ai_subject_mask.size
        for i in range(count+1):
            q=i/max(1,count); x=p1[0]+(p2[0]-p1[0])*q; y=p1[1]+(p2[1]-p1[1])*q
            px=int(x-stamp.width/2); py=int(y-stamp.height/2)
            # Edit only the region touched by the brush. The old version allocated
            # a full source-size grayscale image for every individual stamp.
            x0=max(0,px); y0=max(0,py); x1=min(mw,px+stamp.width); y1=min(mh,py+stamp.height)
            if x1<=x0 or y1<=y0:continue
            sx0=x0-px; sy0=y0-py; sx1=sx0+(x1-x0); sy1=sy0+(y1-y0)
            brush=stamp.crop((sx0,sy0,sx1,sy1)); region=self.ai_subject_mask.crop((x0,y0,x1,y1))
            region=ImageChops.subtract(region,brush) if mode=="Erase" else ImageChops.lighter(region,brush)
            self.ai_subject_mask.paste(region,(x0,y0))
        self._schedule_repair_preview()

    def repair_drag_start(self,event):
        self._repair_cursor=(event.x,event.y)
        if self._repair_space_down:return self.repair_pan_start(event)
        pt=self._repair_source_point(event)
        if pt is None:return "break"
        self.mask_repair_undo.append(self.ai_subject_mask.copy()); self.mask_repair_undo=self.mask_repair_undo[-50:]; self.mask_repair_redo.clear(); self._repair_last=pt
        self._paint_repair_segment(pt,pt,bool(event.state & 0x0008)); return "break"

    def repair_drag_move(self,event):
        self._repair_cursor=(event.x,event.y)
        if self._repair_space_down:return self.repair_pan_move(event)
        pt=self._repair_source_point(event)
        if pt is None or self._repair_last is None:
            self.draw_canvas_overlays(); return "break"
        self._paint_repair_segment(self._repair_last,pt,bool(event.state & 0x0008)); self._repair_last=pt
        self.draw_canvas_overlays(); return "break"

    def repair_drag_end(self,event):
        if self._repair_space_down:return self.repair_pan_end(event)
        self._repair_last=None
        if self._repair_preview_job:
            try:self.after_cancel(self._repair_preview_job)
            except Exception:pass
            self._repair_preview_job=None
        self._flush_repair_preview(); return "break"

    def repair_motion(self,event):
        if not self.mask_repair_enabled.get():return
        self._repair_cursor=(event.x,event.y); self.draw_canvas_overlays()

    def repair_wheel(self,event,fine=False):
        current=self.mask_repair_size.get(); direction=1 if event.delta>0 else -1
        delta=1 if fine else max(2,round(current*.08)); value=max(1,min(4000,current+direction*delta))
        self.mask_repair_size.set(value); self._sync_display(self.mask_repair_size); self.draw_canvas_overlays(); return "break"

    def repair_rotate_start(self,event):self._repair_rotate_x=event.x; return "break"
    def repair_rotate_move(self,event):
        if getattr(self,"_repair_rotate_x",None) is None:return "break"
        self.mask_repair_angle.set(max(-180,min(180,self.mask_repair_angle.get()+(event.x-self._repair_rotate_x)*.6))); self._repair_rotate_x=event.x; self._sync_display(self.mask_repair_angle); self.draw_canvas_overlays(); return "break"
    def repair_rotate_end(self,event):self._repair_rotate_x=None; return "break"

    def undo_mask_repair(self):
        if not self.mask_repair_undo or self.ai_subject_mask is None:return
        self.mask_repair_redo.append(self.ai_subject_mask.copy()); self.ai_subject_mask=self.mask_repair_undo.pop(); self.apply_subject_mask(); self.schedule_preview(0)
    def redo_mask_repair(self):
        if not self.mask_repair_redo or self.ai_subject_mask is None:return
        self.mask_repair_undo.append(self.ai_subject_mask.copy()); self.ai_subject_mask=self.mask_repair_redo.pop(); self.apply_subject_mask(); self.schedule_preview(0)
    def reset_ai_mask(self):
        if self.ai_subject_mask_original is None:return
        self.mask_repair_undo.append(self.ai_subject_mask.copy()); self.ai_subject_mask=self.ai_subject_mask_original.copy(); self.mask_repair_redo.clear(); self.apply_subject_mask(); self.schedule_preview(0)

    def _require_subject_mask(self):
        if self.ai_subject_mask is not None:return True
        messagebox.showinfo(APP_NAME,"Run ISOLATE SUBJECT first to generate an AI subject mask."); return False

    def apply_subject_mask(self):
        if not self._require_subject_mask() or self.source_original is None:return
        base=self.source_original.copy().convert("RGBA"); base.putalpha(self.ai_subject_mask.resize(base.size,Image.Resampling.LANCZOS)); self.source=base
        self.update_tech_status(); self.schedule_preview(0); self.refresh_isolation_status(); self.show_transform_hud("AI MASK // SUBJECT",900)

    def apply_background_mask(self):
        if not self._require_subject_mask() or self.source_original is None:return
        base=self.source_original.copy().convert("RGBA"); base.putalpha(ImageOps.invert(self.ai_subject_mask.resize(base.size,Image.Resampling.LANCZOS))); self.source=base
        self.update_tech_status(); self.schedule_preview(0); self.refresh_isolation_status(); self.show_transform_hud("AI MASK // BACKGROUND",900)

    def export_subject_mask(self):
        if not self._require_subject_mask():return
        p=filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG","*.png")],initialfile="gofit-subject-mask.png")
        if p:
            try:self.ai_subject_mask.save(p,"PNG"); messagebox.showinfo(APP_NAME,f"Mask saved:\n{p}")
            except Exception as exc:messagebox.showerror(APP_NAME,f"Could not save mask:\n{exc}")

    def restore_original_source(self):
        if self.source_original is None:return
        self.source=self.source_original.copy(); self.update_tech_status(); self.schedule_preview(0); self.refresh_isolation_status()
        self.show_transform_hud("SOURCE RESTORED // ORIGINAL",900)

    def open_image(self):
        p=filedialog.askopenfilename(filetypes=[("Images","*.png *.jpg *.jpeg *.webp *.bmp"),("All files","*.*")])
        if p:
            try:
                with Image.open(p) as image_file:
                    self.source=ImageOps.exif_transpose(image_file).convert("RGBA")
                self.source_original=self.source.copy(); self.source_path=p
                self.update_tech_status(); self.refresh_isolation_status(); self.schedule_preview(0)
            except Exception as e:messagebox.showerror(APP_NAME,f"Could not open image:\n{e}")

    def _project_document(self):
        variable_names=[
            "ratio","size","xpos","ypos","rotation","xstretch","ystretch",
            "glyph_visibility","glyph_reveal","reveal_direction","invert",
            "show_outline","show_mask","bg_mode","blur_radius","bg_darkness",
            "bg_zoom","glyph_enabled","gradient_direction","border_width",
            "border_style","border_placement","decoration_glyph","repeat_size",
            "repeat_spacing","foreground_mode","copy_layout","copy_count",
            "copy_columns","copy_x_spacing","copy_y_spacing","copy_scale_step",
            "copy_rotation_step","image_zoom","image_x","image_y","image_rotation",
            "image_skew_x","image_skew_y","image_turn_x","image_turn_y",
            "show_image_bounds","show_grid","snap_grid","grid_thirds",
            "grid_divisions","grid_opacity",
        ]
        settings={}
        for name in variable_names:
            variable=getattr(self,name,None)
            if variable is not None and hasattr(variable,"get"):
                settings[name]=variable.get()
        settings.update({
            "glyph":self.glyph,
            "font_path":self.font_path,
            "bg":self.bg,
            "bg2":self.bg2,
            "border_color":self.border_color,
        })
        ai_mask=None
        if self.ai_subject_mask is not None:
            buffer=io.BytesIO()
            self.ai_subject_mask.save(buffer,"PNG")
            ai_mask=base64.b64encode(buffer.getvalue()).decode("ascii")
        return {
            "format":"gofit-project",
            "version":1,
            "source_path":getattr(self,"source_path",None),
            "background_image_path":getattr(self,"background_image_path",None),
            "settings":settings,
            "mask_layers":copy.deepcopy(getattr(self,"mask_layers",[])),
            "active_layer":getattr(self,"active_layer",0),
            "ai_subject_mask_png":ai_mask,
        }

    def save_project(self):
        p=filedialog.asksaveasfilename(defaultextension=".gofit.json",filetypes=[("GoFit project","*.gofit.json"),("JSON","*.json")],initialfile="gofit-project.gofit.json")
        if not p:return
        try:
            with open(p,"w",encoding="utf-8") as project_file:
                json.dump(self._project_document(),project_file,ensure_ascii=False,indent=2)
            messagebox.showinfo(APP_NAME,f"Project saved:\n{p}")
        except Exception as exc:
            messagebox.showerror(APP_NAME,f"Could not save project:\n{exc}")

    def _resolve_project_path(self,project_path,stored_path):
        if not stored_path:return None
        if os.path.isabs(stored_path):
            return stored_path if os.path.isfile(stored_path) else None
        candidate=os.path.normpath(os.path.join(os.path.dirname(project_path),stored_path))
        return candidate if os.path.isfile(candidate) else None

    def open_project(self):
        p=filedialog.askopenfilename(filetypes=[("GoFit project","*.gofit.json"),("JSON","*.json"),("All files","*.*")])
        if not p:return
        try:
            with open(p,"r",encoding="utf-8") as project_file:
                document=json.load(project_file)
            if document.get("format")!="gofit-project":raise ValueError("This is not a GoFit project file.")
        except Exception as exc:
            messagebox.showerror(APP_NAME,f"Could not open project:\n{exc}")
            return

        settings=document.get("settings",{})
        missing=[]
        source_path=self._resolve_project_path(p,document.get("source_path"))
        if source_path:
            try:
                with Image.open(source_path) as image_file:
                    self.source=ImageOps.exif_transpose(image_file).convert("RGBA")
                self.source_original=self.source.copy(); self.source_path=source_path
            except Exception as exc:missing.append(f"Source image: {exc}")
        elif document.get("source_path"):missing.append("Source image file")

        background_path=self._resolve_project_path(p,document.get("background_image_path"))
        if background_path:
            try:
                with Image.open(background_path) as image_file:
                    self.background_image=ImageOps.exif_transpose(image_file).convert("RGBA")
                self.background_image_path=background_path
            except Exception as exc:missing.append(f"Background image: {exc}")
        elif document.get("background_image_path"):missing.append("Background image file")

        for name,value in settings.items():
            if name in ("glyph","font_path","bg","bg2","border_color"):continue
            variable=getattr(self,name,None)
            if variable is not None and hasattr(variable,"set"):
                try:
                    variable.set(value)
                    if hasattr(variable,"_display"):self._sync_display(variable)
                except (TypeError,ValueError,tk.TclError):continue
        self.glyph=settings.get("glyph",self.glyph)
        self.glyph_var.set(self.glyph)
        self.font_path=settings.get("font_path")
        if self.font_path:
            self.font_label.configure(text=os.path.basename(self.font_path))
        self.bg=settings.get("bg",self.bg)
        self.bg2=settings.get("bg2",self.bg2)
        self.border_color=settings.get("border_color",self.border_color)
        if "ratio" in settings:
            self.ratio.set(settings["ratio"]); self.target=PRESETS.get(settings["ratio"],PRESETS["16:9"])

        ai_mask_data=document.get("ai_subject_mask_png")
        if ai_mask_data:
            try:
                with Image.open(io.BytesIO(base64.b64decode(ai_mask_data))) as mask_file:
                    self.ai_subject_mask=mask_file.convert("L")
                self.ai_subject_mask_original=self.ai_subject_mask.copy()
                self.mask_repair_undo.clear(); self.mask_repair_redo.clear()
                if self.source_original is not None:
                    base=self.source_original.copy().convert("RGBA")
                    base.putalpha(self.ai_subject_mask.resize(base.size,Image.Resampling.LANCZOS))
                    self.source=base
            except Exception as exc:missing.append(f"AI mask: {exc}")

        saved_layers=document.get("mask_layers")
        if isinstance(saved_layers,list):
            self.mask_layers=copy.deepcopy(saved_layers)
            saved_active=max(0,min(int(document.get("active_layer",0)),len(self.mask_layers)-1)) if self.mask_layers else 0
            self.active_layer=saved_active
            if self.mask_layers:self.apply_mask_layer(self.mask_layers[self.active_layer])
            self.refresh_layer_list()

        self.update_tech_status(); self.refresh_isolation_status(); self.schedule_preview(0)
        self.checkpoint()
        if missing:
            messagebox.showwarning(APP_NAME,"Project loaded with missing external files:\n\n"+ "\n".join(missing))
        else:
            messagebox.showinfo(APP_NAME,f"Project loaded:\n{p}")
    def choose_font(self):
        p=filedialog.askopenfilename(filetypes=[("Font files","*.ttf *.otf"),("All files","*.*")])
        if p:self.font_path=p; self.font_label.configure(text=os.path.basename(p)); self.schedule_preview()
    def _set_glyph_children_state(self,enabled):
        def walk(widget):
            for child in widget.winfo_children():
                try: child.configure(state="normal" if enabled else "disabled")
                except tk.TclError: pass
                walk(child)
        walk(self.glyph_section)

    def _finish_glyph_visibility(self,expanded):
        self.glyph_expanded=expanded
        if expanded:
            if not self.glyph_section.winfo_manager():self.glyph_section.pack(fill="x")
            self.glyph_disclosure.configure(text="▼")
        else:
            self.glyph_section.pack_forget(); self.glyph_disclosure.configure(text="▶")
        self._sync_tool_scrollregion()

    def animate_glyph_section(self,expand):
        # Tk widgets do not support native opacity; use a tiny 5-frame slide instead.
        if self._glyph_anim_job:
            try:self.after_cancel(self._glyph_anim_job)
            except Exception:pass
        if expand:
            self.glyph_section.pack(fill="x"); self.glyph_section.update_idletasks(); target=max(1,self.glyph_section.winfo_reqheight()); steps=range(1,6)
        else:
            self.glyph_section.update_idletasks(); target=max(1,self.glyph_section.winfo_height()); steps=range(4,-1,-1)
        seq=list(steps)
        def frame(i=0):
            if i>=len(seq):
                self.glyph_section.configure(height=0); self.glyph_section.pack_propagate(True); self._finish_glyph_visibility(expand); self._glyph_anim_job=None; return
            frac=seq[i]/5; self.glyph_section.pack_propagate(False); self.glyph_section.configure(height=max(1,int(target*frac))); self._sync_tool_scrollregion(); self._glyph_anim_job=self.after(28,lambda:frame(i+1))
        frame()

    def toggle_glyph_enabled(self):
        enabled=self.glyph_enabled.get(); self._set_glyph_children_state(enabled)
        if enabled:
            if not self.glyph_expanded:self.animate_glyph_section(True)
        else:
            if self.glyph_expanded:self.animate_glyph_section(False)
        self.update_edit_status(); self.schedule_preview(0); self.checkpoint()

    def toggle_glyph_collapse(self):
        # Manual collapse does not disable the mask; it only tucks the properties away.
        if not self.glyph_enabled.get():return
        self.animate_glyph_section(not self.glyph_expanded)

    def toggle_glyph_section(self):
        # Compatibility hook used by undo/restore from older builds.
        enabled=self.glyph_enabled.get(); self._set_glyph_children_state(enabled)
        if not enabled:self._finish_glyph_visibility(False)
        elif not self.glyph_expanded:self._finish_glyph_visibility(True)
        self.schedule_preview(0)
        if not self._restoring:self.checkpoint()

    def pick_color(self):
        c=colorchooser.askcolor(color=self.bg)[1]
        if c:self.bg=c; self.bg_mode.set("Solid color"); self.schedule_preview(); self.checkpoint()
    def pick_border_color(self):
        c=colorchooser.askcolor(color=self.border_color)[1]
        if c:self.border_color=c; self.schedule_preview(0); self.checkpoint()
    def pick_color2(self):
        c=colorchooser.askcolor(color=self.bg2)[1]
        if c:self.bg2=c; self.bg_mode.set("Gradient"); self.schedule_preview(0); self.checkpoint()
    def choose_background_image(self):
        p=filedialog.askopenfilename(filetypes=[("Images","*.png *.jpg *.jpeg *.webp *.bmp"),("All files","*.*")])
        if p:
            try:
                with Image.open(p) as image_file:
                    self.background_image=ImageOps.exif_transpose(image_file).convert("RGBA")
                self.background_image_path=p; self.bg_mode.set("Image"); self.schedule_preview(0); self.checkpoint()
            except Exception as e:messagebox.showerror(APP_NAME,f"Could not open background image:\n{e}")
    def change_ratio(self):self.target=PRESETS[self.ratio.get()]; self.update_tech_status(); self.schedule_preview()
    def on_glyph(self):
        t=self.glyph_var.get()
        if t:self.glyph=t[0]; self.schedule_preview()

    def glyph_candidates(self, mode="All"):
        # Practical browse ranges. This avoids attempting to instantiate all 1.1M Unicode code points.
        ranges=[(0x21,0x7E),(0xA1,0x2FF),(0x2000,0x206F),(0x20A0,0x20CF),(0x2100,0x214F),(0x2190,0x21FF),(0x2200,0x22FF),(0x2300,0x23FF),(0x2460,0x24FF),(0x2500,0x257F),(0x25A0,0x25FF),(0x2600,0x26FF),(0x2700,0x27BF),(0x2B00,0x2BFF)]
        chars=[]
        for a,b in ranges:
            for cp in range(a,b+1):
                ch=chr(cp); cat=unicodedata.category(ch); name=unicodedata.name(ch,"")
                if mode=="Favorites" and ch not in self.glyph_favorites: continue
                if mode=="Letters" and not cat.startswith("L"): continue
                if mode=="Numbers" and not cat.startswith("N"): continue
                if mode=="Symbols" and not (cat.startswith("S") or cat.startswith("P")): continue
                if mode=="Shapes" and not any(k in name for k in ("CIRCLE","SQUARE","TRIANGLE","DIAMOND","STAR","HEART","ARROW","BLOCK","BOX","WAVE")): continue
                if mode not in ("All","Favorites","Letters","Numbers","Symbols","Shapes"): continue
                chars.append(ch)
        if mode=="Favorites": chars=list(sorted(self.glyph_favorites,key=ord))
        return chars

    def glyph_signature(self, font, ch, size=42):
        try:
            bbox=font.getbbox(ch)
            if not bbox or bbox[2]-bbox[0] <= 0 or bbox[3]-bbox[1] <= 0:return None
            im=Image.new("L",(64,64),0); d=ImageDraw.Draw(im); b=d.textbbox((0,0),ch,font=font)
            x=(64-(b[2]-b[0]))//2-b[0]; y=(64-(b[3]-b[1]))//2-b[1]; d.text((x,y),ch,font=font,fill=255)
            tiny=im.resize((16,16),Image.Resampling.BILINEAR)
            return bytes(255 if v>40 else 0 for v in tiny.get_flattened_data())
        except Exception:return None

    def open_glyph_picker(self):
        win=tk.Toplevel(self); win.title("GoFit // GLYPH LIBRARY"); win.geometry("720x640"); win.transient(self)
        outer=ttk.Frame(win,padding=12); outer.pack(fill="both",expand=True)
        ttk.Label(outer,text="GLYPH LIBRARY // 文字・形",style="Title.TLabel").pack(anchor="w")
        fontrow=ttk.Frame(outer); fontrow.pack(fill="x",pady=(0,8))
        picker_font_label=ttk.Label(fontrow,text=os.path.basename(self.font_path) if self.font_path else "Windows default font"); picker_font_label.pack(side="left")
        controls=ttk.Frame(outer); controls.pack(fill="x")
        filt=tk.StringVar(value="All"); combo=ttk.Combobox(controls,textvariable=filt,state="readonly",values=["All","Shapes","Symbols","Letters","Numbers","Favorites"],width=12); combo.pack(side="left")
        status=tk.StringVar(value="Ready")
        ttk.Label(controls,textvariable=status).pack(side="left",padx=10)
        selected=tk.StringVar(value=self.glyph); info=tk.StringVar(value="")
        ttk.Label(outer,textvariable=info).pack(anchor="w",pady=6)
        host=ttk.Frame(outer); host.pack(fill="both",expand=True)
        cv=tk.Canvas(host,highlightthickness=0); sb=ttk.Scrollbar(host,orient="vertical",command=cv.yview,style="Warm.Vertical.TScrollbar"); cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
        grid=ttk.Frame(cv); wid=cv.create_window((0,0),window=grid,anchor="nw")
        grid.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all"))); cv.bind("<Configure>",lambda e:cv.itemconfigure(wid,width=e.width))
        footer=ttk.Frame(outer); footer.pack(fill="x",pady=(8,0)); preview=ttk.Label(footer,text=self.glyph,font=("Segoe UI Symbol",28)); preview.pack(side="left")
        fav_btn=ttk.Button(footer,text="☆ FAVORITE"); fav_btn.pack(side="left",padx=8)
        def choose(ch):
            selected.set(ch); preview.configure(text=ch); info.set(f"U+{ord(ch):04X}  {unicodedata.name(ch,'UNNAMED GLYPH')}"); fav_btn.configure(text="★ FAVORITE" if ch in self.glyph_favorites else "☆ FAVORITE")
        def use(close=False):
            ch=selected.get()
            if ch:self.glyph=ch; self.glyph_var.set(ch); self.schedule_preview(0); self.checkpoint()
            if close:win.destroy()
        def fav():
            ch=selected.get()
            if not ch:return
            if ch in self.glyph_favorites:self.glyph_favorites.remove(ch)
            else:self.glyph_favorites.add(ch)
            choose(ch)
            if filt.get()=="Favorites": rebuild()
        fav_btn.configure(command=fav)
        ttk.Button(footer,text="USE GLYPH",command=lambda:use(False)).pack(side="right"); ttk.Button(footer,text="USE + CLOSE",command=lambda:use(True)).pack(side="right",padx=6)
        cell_imgs=[]
        def rebuild(*_):
            for child in grid.winfo_children():child.destroy()
            cell_imgs.clear(); chars=self.glyph_candidates(filt.get()); cols=9
            try: font=self.get_font(34)
            except Exception:return
            shown=0; duplicates=0; seen={}
            status.set("PLEASE HOLD… scanning glyph shapes"); win.update_idletasks()
            for idx,ch in enumerate(chars):
                if idx % 100 == 0:
                    status.set(f"PLEASE HOLD… {idx}/{len(chars)}"); win.update_idletasks()
                try:
                    box=font.getbbox(ch)
                    if not box or box[2]-box[0] <= 0 or box[3]-box[1] <= 0: continue
                except Exception: continue
                sig=self.glyph_signature(font,ch)
                if filt.get() != "Favorites" and sig is not None and sig in seen:
                    duplicates+=1; continue
                if sig is not None: seen[sig]=ch
                im=Image.new("RGBA",(54,54),(0,0,0,0)); d=ImageDraw.Draw(im); bbox=d.textbbox((0,0),ch,font=font); x=(54-(bbox[2]-bbox[0]))//2-bbox[0]; y=(54-(bbox[3]-bbox[1]))//2-bbox[1]
                glyph_color=(242,239,223,255) if self.dark_mode.get() else (35,32,29,255)
                d.text((x,y),ch,font=font,fill=glyph_color)
                photo=ImageTk.PhotoImage(im); cell_imgs.append(photo); b=ttk.Button(grid,image=photo,command=lambda c=ch:choose(c)); b.grid(row=shown//cols,column=shown%cols,padx=2,pady=2,sticky="nsew"); b.bind("<Double-1>",lambda e,c=ch:(choose(c),use(True))); shown+=1
            for c in range(cols):grid.columnconfigure(c,weight=1)
            info.set(f"{shown} unique glyphs · {duplicates} duplicates hidden · {filt.get()}")
            status.set("Ready")
        def change_picker_font():
            p=filedialog.askopenfilename(parent=win,filetypes=[("Font files","*.ttf *.otf"),("All files","*.*")])
            if p:
                self.font_path=p; self.font_label.configure(text=os.path.basename(p)); picker_font_label.configure(text=os.path.basename(p)); rebuild(); self.schedule_preview(0); self.checkpoint()
        ttk.Button(fontrow,text="CHANGE FONT…",command=change_picker_font).pack(side="right")
        combo.bind("<<ComboboxSelected>>",rebuild); choose(self.glyph); rebuild()
        def picker_wheel(event):
            cv.yview_scroll(int(-event.delta/120),"units"); return "break"
        def picker_enter(event=None): win.bind_all("<MouseWheel>",picker_wheel)
        def picker_leave(event=None): win.unbind_all("<MouseWheel>")
        cv.bind("<MouseWheel>",picker_wheel); host.bind("<Enter>",picker_enter); host.bind("<Leave>",picker_leave); grid.bind("<Enter>",picker_enter)

    def get_font(self,fs):
        if self.font_path:return ImageFont.truetype(self.font_path,fs)
        wd=os.environ.get("WINDIR",r"C:\Windows")
        for p in [os.path.join(wd,"Fonts","arial.ttf"),os.path.join(wd,"Fonts","segoeui.ttf"),"DejaVuSans.ttf"]:
            try:return ImageFont.truetype(p,fs)
            except OSError:pass
        raise OSError("No scalable font found. Choose a TTF or OTF font.")

    def copy_transforms(self):
        layout=self.copy_layout.get(); count=max(1,int(round(self.copy_count.get()))); cols=max(1,int(round(self.copy_columns.get())))
        dx=self.copy_x_spacing.get(); dy=self.copy_y_spacing.get(); result=[]
        for i in range(count):
            if layout=="Single": row=col=0
            elif layout=="Row": row=0; col=i
            elif layout=="Column": row=i; col=0
            else: row=i//cols; col=i%cols
            result.append((col*dx,row*dy,i*self.copy_scale_step.get(),i*self.copy_rotation_step.get()))
        return result

    def make_one_mask(self,size,x_pct,y_pct,size_pct,rotation):
        w,h=size; mask=Image.new("L",size,0); fs=max(10,int(min(w,h)*size_pct/100))
        font=self.get_font(fs); d=ImageDraw.Draw(mask); bbox=d.textbbox((0,0),self.glyph,font=font)
        gw=max(1,bbox[2]-bbox[0]); gh=max(1,bbox[3]-bbox[1]); gm=Image.new("L",(gw+20,gh+20),0)
        ImageDraw.Draw(gm).text((10-bbox[0],10-bbox[1]),self.glyph,fill=255,font=font)
        nw=max(1,int(gm.width*self.xstretch.get()/100)); nh=max(1,int(gm.height*self.ystretch.get()/100))
        gm=gm.resize((nw,nh),Image.Resampling.LANCZOS).rotate(rotation,expand=True,resample=Image.Resampling.BICUBIC)
        cx=w*x_pct/100; cy=h*y_pct/100; x=int(cx-gm.width/2); y=int(cy-gm.height/2)
        mask.paste(gm,(x,y),gm); return mask,(x,y,x+gm.width,y+gm.height),(cx,cy)

    def make_mask(self,size,guide=False):
        combined=Image.new("L",size,0); all_bounds=[]; centers=[]
        for dx,dy,scale_step,rot_step in self.copy_transforms():
            size_pct=max(1,self.size.get()+scale_step)
            one,bounds,center=self.make_one_mask(size,self.xpos.get()+dx,self.ypos.get()+dy,size_pct,self.rotation.get()+rot_step)
            combined=ImageChops.lighter(combined,one); all_bounds.append(bounds); centers.append(center)
        raw=combined.copy(); mask=ImageOps.invert(combined) if self.invert.get() else combined.copy()
        if all_bounds:
            bounds=(min(v[0] for v in all_bounds),min(v[1] for v in all_bounds),max(v[2] for v in all_bounds),max(v[3] for v in all_bounds))
        else: bounds=(0,0,0,0)
        center=centers[0] if centers else (0,0)
        return mask,raw,bounds,center

    def build_background(self,size):
        W,H=size; mode=self.bg_mode.get()
        if mode=="Transparent":return Image.new("RGBA",size,(0,0,0,0))
        if mode=="Solid color":return Image.new("RGBA",size,self.bg)
        if mode=="Gradient":
            from PIL import ImageColor
            c1=ImageColor.getrgb(self.bg); c2=ImageColor.getrgb(self.bg2); direction=self.gradient_direction.get()
            grad=Image.new("RGBA",size)
            if direction=="Vertical":
                strip=Image.new("RGBA",(1,H))
                for y in range(H):
                    t=y/max(1,H-1); strip.putpixel((0,y),tuple(round(c1[i]*(1-t)+c2[i]*t) for i in range(3))+(255,))
                return strip.resize(size)
            if direction=="Horizontal":
                strip=Image.new("RGBA",(W,1))
                for x in range(W):
                    t=x/max(1,W-1); strip.putpixel((x,0),tuple(round(c1[i]*(1-t)+c2[i]*t) for i in range(3))+(255,))
                return strip.resize(size)
            px=grad.load(); diag_left=direction=="Diagonal ↙"; radial=direction=="Radial"
            import math
            maxr=max(1,math.hypot(W/2,H/2))
            for y in range(H):
                for x in range(W):
                    if radial:t=min(1,math.hypot(x-W/2,y-H/2)/maxr)
                    elif diag_left:t=((W-1-x)+y)/max(1,(W-1)+(H-1))
                    else:t=(x+y)/max(1,(W-1)+(H-1))
                    px[x,y]=tuple(round(c1[i]*(1-t)+c2[i]*t) for i in range(3))+(255,)
            return grad
        base=self.background_image if mode=="Image" and self.background_image is not None else self.source
        if base is None:return Image.new("RGBA",size,self.bg)
        zoom=max(1.0,self.bg_zoom.get()/100.0)
        cover=ImageOps.fit(base,(max(1,int(W*zoom)),max(1,int(H*zoom))),Image.Resampling.LANCZOS)
        if cover.size!=size:
            l=(cover.width-W)//2; t=(cover.height-H)//2; cover=cover.crop((l,t,l+W,t+H))
        if mode=="Mirror":cover=ImageOps.mirror(cover)
        # Blur radius is expressed in output pixels; scale it down for fast preview renders.
        if mode in ("Blurred image","Image") and self.blur_radius.get()>0:
            # Apply the selected radius directly at preview size. Scaling 80px down to a
            # few preview pixels made large values paradoxically look almost unblurred.
            radius=max(0.5,self.blur_radius.get())
            cover=cover.filter(ImageFilter.GaussianBlur(radius))
        dark=max(0,min(100,self.bg_darkness.get()))/100
        if dark>0:cover=Image.blend(cover,Image.new("RGBA",size,(0,0,0,255)),dark)
        return cover

    def apply_glyph_reveal(self,mask):
        pct=max(0,min(100,self.glyph_reveal.get()))/100.0
        if pct>=1:return mask
        bbox=mask.getbbox()
        if not bbox:return mask
        l,t,r,b=bbox; clip=Image.new("L",mask.size,0); d=ImageDraw.Draw(clip); direction=self.reveal_direction.get()
        if direction=="Top to bottom": d.rectangle((l,t,r,t+(b-t)*pct),fill=255)
        elif direction=="Bottom to top": d.rectangle((l,b-(b-t)*pct,r,b),fill=255)
        elif direction=="Left to right": d.rectangle((l,t,l+(r-l)*pct,b),fill=255)
        elif direction=="Right to left": d.rectangle((r-(r-l)*pct,t,r,b),fill=255)
        else:
            cx=(l+r)/2; cy=(t+b)/2; hw=(r-l)*pct/2; hh=(b-t)*pct/2; d.rectangle((cx-hw,cy-hh,cx+hw,cy+hh),fill=255)
        return ImageChops.multiply(mask,clip)

    def decorative_ring(self,raw,size):
        style=self.border_style.get(); bw=int(round(self.border_width.get()))
        if bw<=0:return None
        placement=self.border_placement.get()
        outer_k=max(3,min(121,bw*2+1)); outer_k+=1-outer_k%2
        outer=raw.filter(ImageFilter.MaxFilter(outer_k)); outside=ImageChops.subtract(outer,raw)
        # MinFilter contracts white regions; difference gives an inner ring.
        inner=raw.filter(ImageFilter.MinFilter(outer_k)); inside=ImageChops.subtract(raw,inner)
        if style=="Solid":
            return inside if placement=="Inside" else (ImageChops.lighter(inside,outside) if placement=="Center" else outside)
        edge=raw.filter(ImageFilter.FIND_EDGES).point(lambda p:255 if p>25 else 0)
        spacing=max(3,int(self.repeat_spacing.get())); deco=max(2,int(self.repeat_size.get())); result=Image.new("L",size,0); rd=ImageDraw.Draw(result)
        # Collect edge points then sample by approximate path distance instead of grid cells.
        pts=[]; ep=edge.load(); W,H=size
        for y in range(H):
            for x in range(W):
                if ep[x,y]>0:pts.append((x,y))
        if len(pts)>25000:pts=pts[::max(1,len(pts)//25000)]
        # Sort around glyph center. This is strongest for closed contours while still producing useful results for odd glyphs.
        import math
        bb=raw.getbbox() or (0,0,W,H); cx=(bb[0]+bb[2])/2; cy=(bb[1]+bb[3])/2
        pts.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
        sampled=[]; last=None; carried=0.0
        for pt in pts:
            if last is None:sampled.append(pt); last=pt; continue
            d=math.hypot(pt[0]-last[0],pt[1]-last[1]); carried+=d; last=pt
            if carried>=spacing:sampled.append(pt); carried=0
        if style=="Scallop":
            rad=deco/2
            for x,y in sampled:rd.ellipse((x-rad,y-rad,x+rad,y+rad),fill=255)
        else:
            ch=(self.decoration_glyph.get() or self.glyph or "●")[0]
            try:font=self.get_font(deco)
            except Exception:return result
            for x,y in sampled:
                box=rd.textbbox((0,0),ch,font=font); rd.text((x-(box[2]-box[0])/2-box[0],y-(box[3]-box[1])/2-box[1]),ch,font=font,fill=255)
        if placement=="Outside":return ImageChops.multiply(result,ImageOps.invert(raw))
        if placement=="Inside":return ImageChops.multiply(result,raw)
        return result

    def build_layer_mask(self,size):
        self.sync_active_layer(); active=self.active_layer; current=self.capture_mask_layer("temp",self.layer_combine.get()); combined=None; active_raw=None; active_bounds=(0,0,0,0); active_center=(0,0)
        self._layer_rendering=True
        try:
            for i,m in enumerate(self.mask_layers):
                if not m.get("enabled",True):continue
                self.apply_mask_layer(m); _mask,raw,bounds,center=self.make_mask(size); raw=self.apply_glyph_reveal(raw)
                opacity=max(0,min(100,m.get("opacity",100)))/100
                if opacity<1:raw=raw.point(lambda p:int(p*opacity))
                if m.get("invert"):raw=ImageOps.invert(raw)
                mode=m.get("combine","Add")
                if combined is None:combined=raw.copy()
                elif mode=="Subtract":combined=ImageChops.subtract(combined,raw)
                elif mode=="Intersect":combined=ImageChops.multiply(combined,raw)
                else:combined=ImageChops.lighter(combined,raw)
                if i==active:active_raw=raw.copy(); active_bounds=bounds; active_center=center
        finally:
            self.apply_mask_layer(current); self.active_layer=active; self._layer_rendering=False
        if combined is None:combined=Image.new("L",size,0)
        return combined,active_raw or combined,active_bounds,active_center

    def _solve_linear(self,a,b):
        # Small Gaussian-elimination solver used for the 8 perspective coefficients.
        n=len(b); m=[list(map(float,a[i]))+[float(b[i])] for i in range(n)]
        for col in range(n):
            pivot=max(range(col,n),key=lambda r:abs(m[r][col]))
            if abs(m[pivot][col])<1e-10:raise ValueError("Degenerate perspective transform")
            m[col],m[pivot]=m[pivot],m[col]
            div=m[col][col]; m[col]=[v/div for v in m[col]]
            for row in range(n):
                if row==col:continue
                f=m[row][col]
                if f:m[row]=[m[row][c]-f*m[col][c] for c in range(n+1)]
        return [m[i][-1] for i in range(n)]

    def _perspective_coeffs(self,dst,srcpts):
        # Pillow expects inverse mapping: output/destination coordinates -> source coordinates.
        a=[]; b=[]
        for (x,y),(u,v) in zip(dst,srcpts):
            a.append([x,y,1,0,0,0,-u*x,-u*y]); b.append(u)
            a.append([0,0,0,x,y,1,-v*x,-v*y]); b.append(v)
        return self._solve_linear(a,b)

    def apply_3d_turn(self,img):
        import math
        tx=max(-70,min(70,self.image_turn_x.get())); ty=max(-70,min(70,self.image_turn_y.get()))
        if abs(tx)<0.001 and abs(ty)<0.001:return img
        w,h=img.size
        # A card-like turn: cosine narrows the turning dimension while sine creates
        # near/far-edge displacement. The canvas expands enough to preserve the quad.
        sx=max(0.18,math.cos(math.radians(ty))); sy=max(0.18,math.cos(math.radians(tx)))
        taper_y=math.sin(math.radians(ty))*h*0.28
        taper_x=math.sin(math.radians(tx))*w*0.28
        margin_x=int(abs(taper_x)+20); margin_y=int(abs(taper_y)+20)
        ow=max(1,int(w*sx)+margin_x*2); oh=max(1,int(h*sy)+margin_y*2)
        cx=ow/2; cy=oh/2; hw=w*sx/2; hh=h*sy/2
        # Destination corners: upper-left, lower-left, lower-right, upper-right.
        dst=[(cx-hw-taper_x/2,cy-hh-taper_y/2),
             (cx-hw+taper_x/2,cy+hh-taper_y/2),
             (cx+hw-taper_x/2,cy+hh+taper_y/2),
             (cx+hw+taper_x/2,cy-hh+taper_y/2)]
        srcpts=[(0,0),(0,h),(w,h),(w,0)]
        coeffs=self._perspective_coeffs(dst,srcpts)
        return img.transform((ow,oh),Image.Transform.PERSPECTIVE,coeffs,Image.Resampling.BICUBIC)

    def compose(self,size,for_export=False):
        W,H=size; bg=self.build_background(size)
        if self.foreground_mode.get()=="Cover canvas": src=ImageOps.fit(self.source,size,Image.Resampling.LANCZOS)
        else: src=ImageOps.contain(self.source,size,Image.Resampling.LANCZOS)
        zoom=max(0.1,self.image_zoom.get()/100); src=src.resize((max(1,int(src.width*zoom)),max(1,int(src.height*zoom))),Image.Resampling.LANCZOS)
        # Interactive perspective-like affine shear. This is intentionally a fast live skew,
        # not four-corner keystone correction.
        import math
        shx=math.tan(math.radians(self.image_skew_x.get())); shy=math.tan(math.radians(self.image_skew_y.get()))
        if abs(shx)>0.0001 or abs(shy)>0.0001:
            sw,sh=src.size; nw=max(1,int(sw+abs(shx)*sh)); nh=max(1,int(sh+abs(shy)*sw))
            ox=max(0,-shx*sh); oy=max(0,-shy*sw)
            src=src.transform((nw,nh),Image.Transform.AFFINE,(1,-shx,-ox,-shy,1,-oy),resample=Image.Resampling.BICUBIC)
        src=self.apply_3d_turn(src)
        if abs(self.image_rotation.get())>0.001: src=src.rotate(self.image_rotation.get(),expand=True,resample=Image.Resampling.BICUBIC)
        cx=W*self.image_x.get()/100; cy=H*self.image_y.get()/100; px=int(cx-src.width/2); py=int(cy-src.height/2)
        self._image_bounds=(px,py,px+src.width,py+src.height)
        layer=Image.new("RGBA",size,(0,0,0,0)); layer.alpha_composite(src,(px,py))
        if not self.glyph_enabled.get():
            out=bg.copy(); out.alpha_composite(layer); return out
        mask,raw,bounds,center=self.build_layer_mask(size)
        mask=ImageChops.multiply(mask,layer.getchannel("A"))
        if self.show_mask.get() and not for_export:return Image.merge("RGBA",(mask,mask,mask,Image.new("L",size,255)))
        out=Image.composite(layer,bg,mask)
        ring=self.decorative_ring(raw,size)
        if ring is not None:
            border=Image.new("RGBA",size,self.border_color); out=Image.composite(border,out,ring)
        if self.show_outline.get() and not for_export:
            edge=raw.filter(ImageFilter.FIND_EDGES).point(lambda p:255 if p>20 else 0)
            cyan=Image.new("RGBA",size,(0,235,255,230)); out.alpha_composite(Image.new("RGBA",size,(0,0,0,0)))
            out=Image.composite(cyan,out,edge)
            od=ImageDraw.Draw(out); x1,y1,x2,y2=bounds
            od.rectangle((x1,y1,x2,y2),outline=(0,235,255,190),width=max(1,int(min(W,H)/500)))
            cx,cy=center; r=max(2,int(min(W,H)/150)); od.line((cx-r,cy,cx+r,cy),fill=(255,70,220,240),width=max(1,r//3)); od.line((cx,cy-r,cx,cy+r),fill=(255,70,220,240),width=max(1,r//3))
        if self.show_image_bounds.get() and not for_export:
            od=ImageDraw.Draw(out); l,t,r,b=getattr(self,"_image_bounds",(0,0,0,0)); width=max(1,int(min(W,H)/400))
            od.rectangle((l,t,r,b),outline=(255,155,143,225),width=width)
            cx=(l+r)/2; cy=(t+b)/2; rr=max(3,int(min(W,H)/140)); od.line((cx-rr,cy,cx+rr,cy),fill=(255,155,143,240),width=width); od.line((cx,cy-rr,cx,cy+rr),fill=(255,155,143,240),width=width)
        return out

    def _sync_display(self,var):
        var._display.set(self._fmt(var.get()))

    def _rotate_value_from_drag(self,var,dx,sensitivity=0.35):
        v=var.get()+dx*sensitivity
        while v>180:v-=360
        while v<-180:v+=360
        var.set(v); self._sync_display(var)

    def rotate_drag_start(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_rotate_start(event)
        if not self.source:return "break"
        if not self.glyph_enabled.get():return self.image_rotate_drag_start(event)
        self._rotate_drag_last=event.x; return "break"

    def rotate_drag_move(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_rotate_move(event)
        if not self.glyph_enabled.get():return self.image_rotate_drag_move(event)
        if self._rotate_drag_last is None:return "break"
        dx=event.x-self._rotate_drag_last; self._rotate_drag_last=event.x; self._rotate_value_from_drag(self.rotation,dx)
        if event.state & 0x0001:self.rotation.set(round(self.rotation.get()/15)*15); self._sync_display(self.rotation)
        self.show_transform_hud(f"ROTATE MASK // {self.rotation.get():+.0f}°"); self.schedule_preview(12); return "break"

    def rotate_drag_end(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_rotate_end(event)
        if not self.glyph_enabled.get():return self.image_rotate_drag_end(event)
        self._rotate_drag_last=None; self.checkpoint(); return "break"

    def turn3d_drag_start(self,event):
        if not self.source:return "break"
        self._turn3d_drag_last=(event.x,event.y); self._turn3d_origin=(event.x,event.y); self._turn3d_axis=None
        return "break"

    def turn3d_drag_move(self,event):
        if self._turn3d_drag_last is None:return "break"
        dx=event.x-self._turn3d_drag_last[0]; dy=event.y-self._turn3d_drag_last[1]
        self._turn3d_drag_last=(event.x,event.y)
        if event.state & 0x0001:
            if self._turn3d_axis is None and max(abs(event.x-self._turn3d_origin[0]),abs(event.y-self._turn3d_origin[1]))>=3:self._turn3d_axis="Y" if abs(event.x-self._turn3d_origin[0])>=abs(event.y-self._turn3d_origin[1]) else "X"
            if self._turn3d_axis=="Y":dy=0
            elif self._turn3d_axis=="X":dx=0
        self.image_turn_y.set(max(-70,min(70,self.image_turn_y.get()+dx*0.22)))
        self.image_turn_x.set(max(-70,min(70,self.image_turn_x.get()-dy*0.22)))
        self._sync_display(self.image_turn_x); self._sync_display(self.image_turn_y)
        self.control_status.set(f"3D TURN // X {self.image_turn_x.get():+.0f}° · Y {self.image_turn_y.get():+.0f}°")
        self.show_transform_hud(self.control_status.get())
        self.schedule_preview(12)
        return "break"

    def turn3d_drag_end(self,event):
        self._turn3d_drag_last=None; self._turn3d_origin=None; self._turn3d_axis=None
        self.update_edit_status(); self.checkpoint()
        return "break"

    def perspective_drag_start(self,event):
        if not self.source:return "break"
        self._perspective_drag_last=(event.x,event.y); self._perspective_origin=(event.x,event.y); self._perspective_axis=None
        return "break"

    def perspective_drag_move(self,event):
        if self._perspective_drag_last is None:return "break"
        dx=event.x-self._perspective_drag_last[0]; dy=event.y-self._perspective_drag_last[1]
        self._perspective_drag_last=(event.x,event.y)
        if event.state & 0x0001:
            if self._perspective_axis is None and max(abs(event.x-self._perspective_origin[0]),abs(event.y-self._perspective_origin[1]))>=3:self._perspective_axis="X" if abs(event.x-self._perspective_origin[0])>=abs(event.y-self._perspective_origin[1]) else "Y"
            if self._perspective_axis=="X":dy=0
            elif self._perspective_axis=="Y":dx=0
        self.image_skew_x.set(max(-60,min(60,self.image_skew_x.get()+dx*0.18)))
        self.image_skew_y.set(max(-60,min(60,self.image_skew_y.get()+dy*0.18)))
        self._sync_display(self.image_skew_x); self._sync_display(self.image_skew_y)
        self.control_status.set("CTRL PERSPECTIVE: X / Y")
        self.show_transform_hud(f"PERSPECTIVE // X {self.image_skew_x.get():+.0f}° · Y {self.image_skew_y.get():+.0f}°")
        self.schedule_preview(12)
        return "break"

    def perspective_drag_end(self,event):
        self._perspective_drag_last=None; self._perspective_origin=None; self._perspective_axis=None
        self.update_edit_status(); self.checkpoint()
        return "break"

    def image_rotate_drag_start(self,event):
        if not self.source:return "break"
        self._image_rotate_drag_last=event.x; return "break"

    def image_rotate_drag_move(self,event):
        if self._image_rotate_drag_last is None:return "break"
        dx=event.x-self._image_rotate_drag_last; self._image_rotate_drag_last=event.x; self._rotate_value_from_drag(self.image_rotation,dx)
        if event.state & 0x0001:self.image_rotation.set(round(self.image_rotation.get()/15)*15); self._sync_display(self.image_rotation)
        self.show_transform_hud(f"ROTATE IMAGE // {self.image_rotation.get():+.0f}°"); self.schedule_preview(12); return "break"

    def image_rotate_drag_end(self,event):
        self._image_rotate_drag_last=None; self.checkpoint(); return "break"

    def center_image(self):
        for var in (self.image_x,self.image_y):var.set(50); self._sync_display(var)
        self.show_transform_hud("IMAGE // CENTER"); self.schedule_preview(0); self.checkpoint()

    def fit_image(self):
        self.foreground_mode.set("Contain"); self.image_zoom.set(100); self._sync_display(self.image_zoom); self.center_image()

    def fill_image(self):
        self.foreground_mode.set("Cover canvas"); self.image_zoom.set(100); self._sync_display(self.image_zoom); self.center_image()

    def center_mask(self):
        self.xpos.set(50); self.ypos.set(50); self._sync_display(self.xpos); self._sync_display(self.ypos)
        self.show_transform_hud("MASK // CENTER"); self.schedule_preview(0); self.checkpoint()

    def contextual_reset(self):
        # Reset the object identified by the status strip.
        if self.glyph_enabled.get():
            self.reset_controls()
        else:
            self.reset_image_transform()

    def reset_image_transform(self):
        for var,val in [(self.image_zoom,100),(self.image_x,50),(self.image_y,50),(self.image_rotation,0),(self.image_skew_x,0),(self.image_skew_y,0),(self.image_turn_x,0),(self.image_turn_y,0)]:var.set(val); self._sync_display(var)
        self.schedule_preview(0); self.checkpoint()

    def image_mouse_wheel(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_view_wheel(event)
        if not self.source:return "break"
        step=5 if event.delta>0 else -5; self.image_zoom.set(max(10,min(500,self.image_zoom.get()+step))); self._sync_display(self.image_zoom); self.schedule_preview(12); self.after_idle(self.checkpoint); return "break"

    def image_shift_mouse_wheel(self,event):
        if not self.source:return "break"
        step=2 if event.delta>0 else -2; v=self.image_rotation.get()+step
        if v>180:v-=360
        if v<-180:v+=360
        self.image_rotation.set(v); self._sync_display(self.image_rotation); self.schedule_preview(12); self.after_idle(self.checkpoint); return "break"

    def image_drag_start(self,event):
        if not self.source or not self._preview_rect:return "break"
        self._image_drag_last=(event.x,event.y); self._image_drag_origin=(event.x,event.y); self._image_drag_axis=None; return "break"

    def image_drag_move(self,event):
        if not getattr(self,"_image_drag_last",None) or not self._preview_rect:return "break"
        l,t,r,b=self._preview_rect; pw=max(1,r-l); ph=max(1,b-t); dx,dy=self._locked_drag_delta(event,self._image_drag_last,self._image_drag_origin,"_image_drag_axis"); self._image_drag_last=(event.x,event.y)
        nx=max(-200,min(300,self.image_x.get()+dx/pw*100)); ny=max(-200,min(300,self.image_y.get()+dy/ph*100)); nx,ny=self._grid_snap_percent(nx,ny,event)
        self.image_x.set(nx); self.image_y.set(ny); self._sync_display(self.image_x); self._sync_display(self.image_y); self.show_transform_hud(f"MOVE IMAGE // X {nx:.1f}% · Y {ny:.1f}%"); self.schedule_preview(12); return "break"

    def image_drag_end(self,event):
        self._image_drag_last=None; self._image_drag_origin=None; self._image_drag_axis=None; self._axis_guide=None; self._snap_guide=None; self.update_edit_status(); self.draw_canvas_overlays(); self.checkpoint(); return "break"

    def mouse_wheel(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_wheel(event,False)
        if not self.source:return "break"
        if not self.glyph_enabled.get():return self.image_mouse_wheel(event)
        step = 10 if event.delta > 0 else -10
        self.size.set(max(10,min(2000,self.size.get()+step)))
        self._sync_display(self.size); self.schedule_preview(12); self.after_idle(self.checkpoint); return "break"

    def shift_mouse_wheel(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_wheel(event,True)
        if not self.source:return "break"
        if not self.glyph_enabled.get():return self.image_shift_mouse_wheel(event)
        step = 2 if event.delta > 0 else -2
        v=self.rotation.get()+step
        if v > 180: v -= 360
        if v < -180: v += 360
        self.rotation.set(v); self._sync_display(self.rotation); self.schedule_preview(12); self.after_idle(self.checkpoint); return "break"

    def reset_controls(self):
        defaults=[(self.size,220),(self.xpos,50),(self.ypos,50),(self.rotation,0),(self.xstretch,100),(self.ystretch,100),(self.glyph_visibility,100),(self.glyph_reveal,100),(self.border_width,0),(self.repeat_size,18),(self.repeat_spacing,24),(self.copy_count,1),(self.copy_columns,4),(self.copy_x_spacing,30),(self.copy_y_spacing,30),(self.copy_scale_step,0),(self.copy_rotation_step,0)]
        for var,val in defaults: var.set(val); self._sync_display(var)
        self.invert.set(False); self.show_outline.set(True); self.show_mask.set(False)
        self.schedule_preview(0); self.checkpoint()

    def save_png(self):
        if not self.source: return
        if not self.save_path: return self.export_png()
        try:
            self.compose(self.target,True).save(self.save_path,"PNG")
            messagebox.showinfo(APP_NAME,f"Saved:\n{self.save_path}")
        except Exception as e: messagebox.showerror(APP_NAME,f"Could not save:\n{e}")

    def _locked_drag_delta(self,event,last,origin,axis_attr):
        dx=event.x-last[0]; dy=event.y-last[1]
        shift=bool(event.state & 0x0001)
        axis=getattr(self,axis_attr,None)
        if shift:
            if axis is None and origin is not None:
                total_x=event.x-origin[0]; total_y=event.y-origin[1]
                if max(abs(total_x),abs(total_y))>=3:
                    axis="X" if abs(total_x)>=abs(total_y) else "Y"
                    setattr(self,axis_attr,axis)
            if axis=="X":dy=0
            elif axis=="Y":dx=0
            if axis:
                self.control_status.set(f"AXIS LOCK: {axis}")
                if self._preview_rect and origin:
                    self._axis_guide=(axis,origin[1] if axis=="X" else origin[0])
                self.show_transform_hud(f"AXIS LOCK // {axis}")
        return dx,dy

    def drag_start(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_drag_start(event)
        if not self.source or not self._preview_rect:return
        if not self.glyph_enabled.get():
            self._image_drag_last=(event.x,event.y); self._image_drag_origin=(event.x,event.y); self._image_drag_axis=None; return "break"
        l,t,r,b=self._preview_rect
        if l <= event.x <= r and t <= event.y <= b:
            self._drag_last=(event.x,event.y); self._drag_origin=(event.x,event.y); self._drag_axis=None

    def drag_move(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_drag_move(event)
        if not self.glyph_enabled.get():return self.image_drag_move(event)
        if not self._drag_last or not self._preview_rect:return
        l,t,r,b=self._preview_rect; pw=max(1,r-l); ph=max(1,b-t)
        dx,dy=self._locked_drag_delta(event,self._drag_last,self._drag_origin,"_drag_axis")
        self._drag_last=(event.x,event.y)
        nx=max(-200,min(300,self.xpos.get()+dx/pw*100)); ny=max(-200,min(300,self.ypos.get()+dy/ph*100))
        nx,ny=self._grid_snap_percent(nx,ny,event)
        self.xpos.set(nx); self.ypos.set(ny)
        self.show_transform_hud(f"MOVE MASK // X {nx:.1f}% · Y {ny:.1f}%")
        self.xpos._display.set(self._fmt(self.xpos.get())); self.ypos._display.set(self._fmt(self.ypos.get()))
        self.schedule_preview(12)

    def drag_end(self,event):
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get():return self.repair_drag_end(event)
        if not self.glyph_enabled.get():return self.image_drag_end(event)
        self._drag_last=None; self._drag_origin=None; self._drag_axis=None; self._axis_guide=None; self._snap_guide=None; self.update_edit_status(); self.draw_canvas_overlays(); self.checkpoint()

    def preview_size(self):
        cw=max(160,self.canvas.winfo_width()-24); ch=max(160,self.canvas.winfo_height()-24); tw,th=self.target
        s=min(cw/tw,ch/th,1.0); return max(1,int(tw*s)),max(1,int(th*s))
    def show_transform_hud(self,text,delay=750):
        self._hud_text=text
        if self._hud_job:
            try:self.after_cancel(self._hud_job)
            except Exception:pass
        self._hud_job=self.after(delay,self.hide_transform_hud)
        self.after_idle(self.draw_canvas_overlays)

    def hide_transform_hud(self):
        self._hud_text=None; self._hud_job=None
        self.after_idle(self.draw_canvas_overlays)

    def draw_canvas_overlays(self):
        if not self._preview_rect:return
        self.canvas.delete("gofit_overlay")
        l,t,r,b=self._preview_rect; w=max(1,r-l); h=max(1,b-t)
        if hasattr(self,"show_grid") and self.show_grid.get():
            div=max(2,int(round(self.grid_divisions.get())))
            opacity=max(5,min(100,self.grid_opacity.get()))
            # Tk canvas has no alpha; blend mint toward the dark preview background.
            k=opacity/100; base=(7,10,16); mint=(98,230,200); salmon=(255,155,143)
            color="#%02x%02x%02x"%tuple(round(base[i]*(1-k)+mint[i]*k) for i in range(3))
            strong="#%02x%02x%02x"%tuple(round(base[i]*(1-k)+salmon[i]*k) for i in range(3))
            for i in range(1,div):
                x=l+w*i/div; y=t+h*i/div
                self.canvas.create_line(x,t,x,b,fill=color,width=1,tags="gofit_overlay")
                self.canvas.create_line(l,y,r,y,fill=color,width=1,tags="gofit_overlay")
            self.canvas.create_line(l+w/2,t,l+w/2,b,fill=strong,width=2,tags="gofit_overlay")
            self.canvas.create_line(l,t+h/2,r,t+h/2,fill=strong,width=2,tags="gofit_overlay")
            if self.grid_thirds.get():
                for f in (1/3,2/3):
                    self.canvas.create_line(l+w*f,t,l+w*f,b,fill=strong,width=2,tags="gofit_overlay")
                    self.canvas.create_line(l,t+h*f,r,t+h*f,fill=strong,width=2,tags="gofit_overlay")
        if self._axis_guide:
            axis,pos=self._axis_guide
            if axis=="X":self.canvas.create_line(l,pos,r,pos,fill="#62e6c8",width=2,dash=(6,4),tags="gofit_overlay")
            else:self.canvas.create_line(pos,t,pos,b,fill="#62e6c8",width=2,dash=(6,4),tags="gofit_overlay")
        if self._snap_guide:
            x,y=self._snap_guide
            if x is not None:self.canvas.create_line(x,t,x,b,fill="#ff9b8f",width=2,tags="gofit_overlay")
            if y is not None:self.canvas.create_line(l,y,r,y,fill="#ff9b8f",width=2,tags="gofit_overlay")
        if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get() and self._repair_cursor and self.ai_subject_mask is not None:
            x,y=self._repair_cursor; rect=getattr(self,"_repair_image_rect",None)
            if rect:
                scale=(rect[2]-rect[0])/max(1,self.ai_subject_mask.width)
                source_size=max(1,self.mask_repair_size.get())
                stamp=self._repair_stamp(source_size,self.mask_repair_shape.get(),self.mask_repair_hardness.get(),self.mask_repair_angle.get())
                target=(max(2,int(stamp.width*scale)),max(2,int(stamp.height*scale)))
                stamp=stamp.resize(target,Image.Resampling.LANCZOS)
                edge=stamp.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v>12 else 0)
                color=(98,230,200,255) if self.mask_repair_mode.get()=="Restore" else (255,155,143,255)
                rgba=Image.new("RGBA",stamp.size,color); rgba.putalpha(edge)
                self._repair_cursor_photo=ImageTk.PhotoImage(rgba)
                self.canvas.create_image(x,y,image=self._repair_cursor_photo,anchor="center",tags="gofit_overlay")
        if self._hud_text:
            self.canvas.create_text(l+12,t+12,anchor="nw",text=self._hud_text,fill="#ff9b8f",font=("Consolas",10,"bold"),tags="gofit_overlay")

    def _grid_snap_percent(self,xpct,ypct,event=None):
        self._snap_guide=None
        if not hasattr(self,"snap_grid") or not self.snap_grid.get():return xpct,ypct
        # Ctrl temporarily bypasses snapping while moving.
        if event is not None and (event.state & 0x0004):return xpct,ypct
        div=max(2,int(round(self.grid_divisions.get()))); step=100/div; threshold=min(2.2,step*0.28)
        sx=round(xpct/step)*step; sy=round(ypct/step)*step
        hitx=abs(xpct-sx)<=threshold; hity=abs(ypct-sy)<=threshold
        if hitx:xpct=sx
        if hity:ypct=sy
        if self._preview_rect and (hitx or hity):
            l,t,r,b=self._preview_rect
            self._snap_guide=(l+(r-l)*xpct/100 if hitx else None,t+(b-t)*ypct/100 if hity else None)
        return xpct,ypct

    def refresh_preview(self):
        self._preview_job=None
        if not self.source:return
        try:
            ps=self.preview_size()
            if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get() and self.ai_subject_mask is not None and self.source_original is not None:
                fit=ImageOps.contain(self.source_original,ps,Image.Resampling.LANCZOS).convert("RGBA")
                zoom=max(.25,min(16.0,self.repair_view_zoom)); iw=max(1,int(fit.width*zoom)); ih=max(1,int(fit.height*zoom))
                # Zoom the fitted repair view. Resizing the full-resolution source directly made
                # 100% effectively equal to source resolution and broke the viewport scale.
                base=fit.resize((iw,ih),Image.Resampling.LANCZOS)
                canvas=Image.new("RGBA",ps,(7,10,16,255)); x=int((ps[0]-iw)/2+self.repair_view_pan[0]); y=int((ps[1]-ih)/2+self.repair_view_pan[1]); mask=self.ai_subject_mask.resize((iw,ih),Image.Resampling.LANCZOS)
                self._repair_image_offset=(x,y,iw,ih)
                mode=self.mask_repair_view.get()
                if mode=="Mask":
                    mcanvas=Image.new("L",ps,0); mcanvas.paste(mask,(x,y)); img=Image.merge("RGBA",(mcanvas,mcanvas,mcanvas,Image.new("L",ps,255)))
                else:
                    canvas.alpha_composite(base,(x,y)); img=canvas
                    if mode=="Overlay":
                        removed=ImageOps.invert(mask); color=Image.new("RGBA",base.size,(255,80,95,150)); overlay=Image.new("RGBA",ps,(0,0,0,0)); overlay.paste(color,(x,y),removed); img.alpha_composite(overlay)
            else:img=self.compose(ps,False)
            self.preview_photo=ImageTk.PhotoImage(img)
            self.canvas.delete("all"); cx=self.canvas.winfo_width()/2; cy=self.canvas.winfo_height()/2
            self.canvas.create_image(cx,cy,image=self.preview_photo,anchor="center")
            self._preview_rect=(cx-ps[0]/2,cy-ps[1]/2,cx+ps[0]/2,cy+ps[1]/2)
            if getattr(self,"mask_repair_enabled",None) and self.mask_repair_enabled.get() and hasattr(self,"_repair_image_offset"):
                ox,oy,iw,ih=self._repair_image_offset
                left=cx-ps[0]/2+ox; top=cy-ps[1]/2+oy
                self._repair_image_rect=(left,top,left+iw,top+ih)
            else:self._repair_image_rect=None
            self.draw_canvas_overlays()
        except Exception as e:
            self.canvas.delete("all"); self.canvas.create_text(20,20,anchor="nw",fill="#ff8080",text=f"Preview error: {e}")
    def export_png(self):
        if not self.source:return
        p=filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG","*.png")],initialfile="gofit-export.png")
        if p:
            try:
                self.compose(self.target,True).save(p,"PNG"); self.save_path=p
                messagebox.showinfo(APP_NAME,f"Saved:\n{p}")
            except Exception as e:messagebox.showerror(APP_NAME,f"Could not export:\n{e}")

if __name__=="__main__":GoFit().mainloop()
