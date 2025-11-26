# -*- coding: utf-8 -*-
"""
Created on Sun Nov 23 14:27:34 2025

@author: Hernan
"""


# funciona bien pero la imagen no esta encuadraqda

!pip install experta==1.9.4
!pip install frozendict==2.3.4 
!pip install Pillow # Asegúrate de que Pillow esté instalado


import tkinter as tk
from tkinter import ttk
from experta import *
from PIL import Image, ImageTk 

# --- 1. Definición de Hechos (Facts) ---
class Pregunta(Fact):
    """Representa un hecho o respuesta del usuario en el sistema."""
    pass

# --- 2. Definición del Motor de Conocimiento (KnowledgeEngine) con GUI (CORREGIDO) ---
class SistemaEstudioGUI(KnowledgeEngine):
    def __init__(self, display_func, **kwargs):
        super().__init__(**kwargs)
        self.display_func = display_func
        self.current_fact_name = None
        self.questions_asked = set()
        self.conclusions = []
        self.inference_path = [] 
        self.state = 'initial'
        self.waiting_for_answer = False
        self.current_simultaneous_facts = None
        # Atributo para almacenar los hechos declarados.
        self.declared_facts = {} 

    @DefFacts()
    def inicial(self):
        self.conclusions = []
        self.questions_asked = set()
        self.inference_path = []
        # Limpiar los hechos al inicio de la consulta.
        self.declared_facts = {} 
        self.state = 'initial'
        self.waiting_for_answer = False 
        self.current_simultaneous_facts = None
        yield Pregunta(iniciar=True)
        
    # MÉTODO CORREGIDO: Sobrescribir el método 'declare' para registrar los hechos.
    def declare(self, fact):
        # 1. Guardar el hecho ANTES de declararlo (para capturar antes de posibles retractos)
        if isinstance(fact, Pregunta) and len(fact.keys()) == 1:
            key = list(fact.keys())[0]
            
            # Excluir hechos internos del motor de control (como finalizar o iniciar)
            if not (key.startswith('finalizada') or key == 'iniciar'):
                self.declared_facts[key] = fact[key]
        
        # 2. Llamar al método declare original de experta
        super().declare(fact)

    def handle_answer(self, answer_value):
        if self.current_fact_name and self.waiting_for_answer:
            self.waiting_for_answer = False
            fact_to_declare = {self.current_fact_name: answer_value}
            
            # Usamos self.declare (que ahora almacena en self.declared_facts)
            fact = Pregunta(**fact_to_declare)
            self.declare(fact) 
            
            self.state = 'running'
            self.continue_inference()
            
    def handle_simultaneous_answer(self, answers):
        pass

    def continue_inference(self):
        self.run()
        
        if not self.waiting_for_answer: 
            if self.conclusions:
                self.display_func(
                    message="✅ Proceso de Inferencia Completo",
                    conclusions=self.conclusions,
                    is_final=True
                )
            else:
                self.display_func(
                    message="El sistema no pudo encontrar una recomendación específica.",
                    conclusions=[{"title": "No hay datos suficientes", "text": "Por favor, reinicia y responde más preguntas."}],
                    is_final=True
                )

    def ask_boolean(self, fact_name, question):
        if fact_name in self.questions_asked:
            return
        self.questions_asked.add(fact_name)
        self.current_fact_name = fact_name
        self.state = 'asking'
        self.waiting_for_answer = True
        self.current_simultaneous_facts = None 
        
        options = {'s': 'Sí', 'n': 'No'}
        self.display_func(question=question, options=options, fact_name=fact_name)

    def ask_choice(self, fact_name, question, choices):
        if fact_name in self.questions_asked:
            return
        self.questions_asked.add(fact_name)
        self.current_fact_name = fact_name
        self.state = 'asking'
        self.waiting_for_answer = True
        self.current_simultaneous_facts = None
        
        self.display_func(question=question, options=choices, fact_name=fact_name)

    def ask_simultaneous_boolean(self, facts_data):
        pass
        
    # --- 3. Reglas de Inferencia ---
    
    @Rule(AS.i << Pregunta(iniciar=True), salience=100)
    def ask_initial_track(self, i):
        self.retract(i)  # Retracta el hecho de control ANTES de preguntar
        self.ask_choice('via_consulta', '¿Sobre qué tema quieres realizar tu consulta?',
                            {'m': 'Modalidad de Examen (Escrito/Oral)', 't': 'Preparación de Materia (Práctica/Teórica)'})

    # RAMIFICACIÓN 1: Modalidad de Examen (M)
    @Rule(Pregunta(via_consulta='m'), salience=98)
    def ask_modalidad_examen(self):
        self.inference_path.append("m1 = Conoce la modalidad del examen final (W=Escrito, ¬W=Oral)")
        self.ask_choice('modalidad', 'Selecciona la modalidad de tu examen:',
                            {'w': 'Examen Escrito', 'u': 'Examen Oral'})

    # RAMIFICACIÓN 2: Tipo de Materia (T)
    @Rule(Pregunta(via_consulta='t'), salience=98)
    def ask_tipo_materia_directo(self):
        self.inference_path.append("m6 = Conoce el tipo de materia (Q=Práctica, ¬Q=Teórica)")
        self.ask_choice('tipo_materia_directo', '¿Qué tipo de materia es?',
                            {'q': 'Materia Práctica', 'nq': 'Materia Teórica'})

    # --- Bloque 1: Reglas para Examen Escrito (W) ---

    @Rule(Pregunta(modalidad='w'), NOT(Pregunta(parciales=W())), salience=90)
    def ask_parciales(self):
        self.inference_path.append("W = Examen escrito → Preguntando por parciales anteriores (T)")
        self.ask_boolean('parciales', '¿Tienes exámenes parciales anteriores de esta materia?')

    @Rule(Pregunta(modalidad='w'), Pregunta(parciales='s'), NOT(Pregunta(finalizada_m2=True)), salience=80)
    def m2_conclusion(self):
        self.inference_path.append("W = Examen escrito, T = Tiene parciales anteriores → m2 = Probabilidad alta de aprobar")
        conclusion = {
            "title": "✨ RECOMENDACIÓN PRINCIPAL",
            "text": "El tener parciales de años anteriores te va a marcar qué temas se repiten y eso te va a subir muchísimo las chances de aprobar. En serio, es una de las mejores estrategias."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m2=True))

    @Rule(Pregunta(modalidad='w'), Pregunta(parciales='n'), NOT(Pregunta(estudiar_temas_principales=W())), salience=80)
    def m4_ask_estudio(self):
        self.inference_path.append("W = Examen escrito, ¬T = No tiene parciales → Preguntando por estudio de temas principales (m3)")
        self.ask_boolean('estudiar_temas_principales', '¿Estás estudiando los temas principales del programa (contenidos clave)?')

    @Rule(Pregunta(modalidad='w'), Pregunta(parciales='n'), Pregunta(estudiar_temas_principales='s'), NOT(Pregunta(finalizada_m4=True)), salience=70)
    def m4_conclusion(self):
        self.inference_path.append("W = Examen escrito, ¬T = No tiene parciales, m3 = Estudia temas principales → m4 = Preparación sólida")
        conclusion = {
            "title": "✨ RECOMENDACIÓN PRINCIPAL",
            "text": "Al no tener parciales anteriores como referencia de temas recurrentes, preparar la materia te llevará más tiempo y esfuerzo enfocarte en los contenidos clave, pero te permitirá manejar la materia de forma sólida."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m4=True))

    @Rule(Pregunta(modalidad='w'), Pregunta(parciales='n'), Pregunta(estudiar_temas_principales='n'), NOT(Pregunta(finalizada_m4_riesgo=True)), salience=70)
    def m4_riesgo_conclusion(self):
        self.inference_path.append("W = Examen escrito, ¬T = No tiene parciales, ¬m3 = No estudia temas principales → m5 = Riesgo de bajo desempeño")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (Riesgo de bajo desempeño)",
            "text": "Si el examen es escrito, no tenés parciales y no estás estudiando los temas principales del programa, es muy probable que tu desempeño en el examen sea bajo. ¡Enfocarte en los contenidos clave es fundamental para rendir bien!"
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m4_riesgo=True))

    # --- Bloque 2: Reglas para Examen Oral (U) [FLUJO CORREGIDO] ---
    
    @Rule(Pregunta(modalidad='u'), NOT(Pregunta(practicar_exposicion=W())), salience=95)
    def ask_practicar_exposicion(self):
        self.inference_path.append("¬W = Examen oral → Preguntando por práctica en voz alta (U)")
        self.ask_boolean('practicar_exposicion', '¿Estás practicando la exposición en voz alta?')

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='n'), NOT(Pregunta(exponer_continuo=W())), salience=90)
    def infer_exponer_continuo_n_para_m26(self):
        self.inference_path.append("¬W = Examen oral, ¬U = No practica en voz alta")
        self.declare(Pregunta(exponer_continuo='n')) 

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='s'), NOT(Pregunta(exponer_continuo=W())), salience=85)
    def ask_exponer_continuo(self):
        self.inference_path.append("¬W = Examen oral, U = Practica en voz alta → Preguntando por exposición continua (V)")
        self.ask_boolean('exponer_continuo', '¿Estás exponiendo la materia de forma continua (repeticiones frecuentes)?')

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='s'), Pregunta(exponer_continuo='s'), NOT(Pregunta(finalizada_m5_oral=True)), salience=70) 
    def m5_oral_conclusion(self):
        self.inference_path.append("¬W = Examen oral, U = Practica en voz alta, V = Expone continuamente → m5 = Alta probabilidad de éxito")
        conclusion = {
            "title": "✨ RECOMENDACIÓN PRINCIPAL",
            "text": "Practicar en voz alta y exponerte de forma continua te va a dar mucha más confianza. Con esa preparación, tenés alta probabilidad de rendir bien y expresarte con fluidez durante el examen."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m5_oral=True))

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='s'), Pregunta(exponer_continuo='n'), NOT(Pregunta(finalizada_m8_oral=True)), salience=75) 
    def m8_oral_conclusion(self):
        self.inference_path.append("¬W = Examen oral, U = Practica en voz alta, ¬V = No expone continuamente → m8 = Preparación oral incompleta")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (Preparación Incompleta)",
            "text": "Aunque practicás en voz alta, la falta de exposición continua hace que tu preparación para el examen oral no sea del todo completa. Incorporar práctica regular te ayudaría a desenvolverte con más soltura. Existe un alto riesgo de fracasar."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m8_oral=True))

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='n'), Pregunta(exponer_continuo='s'), NOT(Pregunta(finalizada_m7_oral=True)), salience=88)
    def m7_oral_conclusion(self):
        self.inference_path.append("¬W = Examen oral, ¬U = No practica en voz alta, V = Expone continuamente → m7 = Riesgo de dificultad al expresarse")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (m24 - Riesgo de Dificultad al Expresarse)",
            "text": "Si el examen es oral y no practicás en voz alta, aunque expongas de forma continua, corrés el riesgo de tener dificultades para expresarte con claridad. Por eso, practicar antes es clave para ganar confianza y fluidez."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m7_oral=True))

    @Rule(Pregunta(modalidad='u'), Pregunta(practicar_exposicion='n'), Pregunta(exponer_continuo='n'), NOT(Pregunta(finalizada_m26=True)), salience=78)
    def m26_conclusion(self):
        self.inference_path.append("¬W = Examen oral, ¬U = No practica en voz alta, ¬V = No expone continuamente → m26 = Alto riesgo de fracaso")
        conclusion = {
            "title": "❌ ALTO RIESGO (Preparación Insuficiente)",
            "text": "Si el examen es oral y no practicás en voz alta ni exponés de forma continua, existe un alto riesgo de fracasar. Por eso, es fundamental entrenar la exposición y practicar en voz alta para rendir bien."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m26=True))

    # --- Bloque 3: Reglas de Estrategias por Tipo de Materia ---

    @Rule(Pregunta(tipo_materia_directo=L('q')), OR(Pregunta(tipo_materia=L('q')), Pregunta(tipo_materia_directo=L('q'))), NOT(Pregunta(resuelve_ejercicios=W())), salience=50)
    def ask_practica_1(self):
        self.inference_path.append("Q = Materia práctica → Preguntando si resuelve ejercicios (m7)")
        self.ask_boolean('resuelve_ejercicios', '¿Estás resolviendo ejercicios?')

    @Rule(Pregunta(tipo_materia_directo=L('q')), OR(Pregunta(tipo_materia=L('q')), Pregunta(tipo_materia_directo=L('q'))), Pregunta(resuelve_ejercicios='n'), NOT(Pregunta(finalizada_m15=True)), salience=48)
    def m15_riesgo_conclusion(self):
        self.inference_path.append("Q = Materia práctica, ¬m7 = No resuelve ejercicios → m15 = Aprendizaje práctico insuficiente")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (Aprendizaje práctico insuficiente)",
            "text": "Si la materia es práctica y no resolvés ejercicios, tu aprendizaje práctico será insuficiente. Es importante practicar con ejercicios para comprender y aplicar los conceptos de manera efectiva."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m15=True))

    @Rule(Pregunta(resuelve_ejercicios='s'), NOT(Pregunta(verifica_gpt=W())), salience=40)
    def ask_practica_2(self):
        self.inference_path.append("m7 = Resuelve ejercicios → Preguntando si verifica con IA (m8)")
        self.ask_boolean('verifica_gpt', '¿Estás usando IA (como GPT) para verificar la coherencia de tus conceptos?')

    @Rule(Pregunta(resuelve_ejercicios='s'), Pregunta(verifica_gpt='s'), NOT(Pregunta(explica_companeros=W())), salience=30)
    def ask_practica_3(self):
        self.inference_path.append("m7 = Resuelve ejercicios, m8 = Verifica con IA → Preguntando si explica a compañeros (m10)")
        self.ask_boolean('explica_companeros', '¿Estás explicando los temas a tus compañeros?')

    @Rule(OR(Pregunta(tipo_materia_directo=L('q')), Pregunta(tipo_materia=L('q'))), Pregunta(resuelve_ejercicios='s'), Pregunta(verifica_gpt='s'), Pregunta(explica_companeros='s'), NOT(Pregunta(finalizada_m11=True)), salience=20)
    def m11_conclusion(self):
        self.inference_path.append("Q = Materia práctica, m7 = Resuelve ejercicios, m8 = Verifica con IA, m10 = Explica a compañeros → m11 = Fijación del conocimiento")
        conclusion = {
            "title": "✨ RECOMENDACIÓN PRINCIPAL )",
            "text": "Cuando la materia es práctica y resolvés ejercicios, adquirís los conceptos de forma más efectiva. Si además verificás lo que hacés con IA y luego se lo explicás a tus compañeros, fijás el conocimiento a largo plazo."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m11=True))

    @Rule(Pregunta(tipo_materia_directo=L('nq')), OR(Pregunta(tipo_materia=L('nq')), Pregunta(tipo_materia_directo=L('nq'))), NOT(Pregunta(usa_resumenes=W())), salience=50)
    def ask_teorica_1(self):
        self.inference_path.append("¬Q = Materia teórica → Preguntando si usa resúmenes (A15)")
        self.ask_boolean('usa_resumenes', '¿Estás usando resúmenes y esquemas?')

    @Rule(Pregunta(tipo_materia_directo=L('nq')), Pregunta(usa_resumenes='n'), NOT(Pregunta(finalizada_m18_riesgo=True)), salience=49) 
    def m18_riesgo_conclusion(self):
        self.inference_path.append("¬Q = Materia teórica, ¬A15 = No usa resúmenes → m18 = Dificultad para comprender conceptos teóricos")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (Dificultad Teórica)",
            "text": "Si la materia es teórica y no usás resúmenes ni esquemas, vas a tener dificultades para comprender los conceptos. Por eso, apoyarte en estos recursos es clave para entender y retener la teoría de manera efectiva."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m18_riesgo=True))

    @Rule(Pregunta(usa_resumenes='s'), NOT(Pregunta(planifica_estudio=W())), salience=40)
    def ask_teorica_2(self):
        self.inference_path.append("A15 = Usa resúmenes → Preguntando si planifica estudio (m12)")
        self.ask_boolean('planifica_estudio', '¿Estás planificando tus horas de estudio?')

    @Rule(Pregunta(tipo_materia_directo=L('nq')), OR(Pregunta(tipo_materia=L('nq')), Pregunta(tipo_materia_directo=L('nq'))), Pregunta(usa_resumenes='s'), Pregunta(planifica_estudio='n'), NOT(Pregunta(finalizada_m12_riesgo=True)), salience=35)
    def m12_riesgo_conclusion(self):
        self.inference_path.append("¬Q = Materia teórica, A15 = Usa resúmenes, ¬m12 = No planifica → m12 = Riesgo en la planificación")
        conclusion = {
            "title": "⚠️ ADVERTENCIA (Riesgo en la planificación)",
            "text": "Estás usando resúmenes, lo cual es bueno para una materia teórica, pero si no planificas tus horas de estudio, corres el riesgo de no cubrir todo el material o de estudiar con estrés. ¡La planificación es clave!"
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m12_riesgo=True))

    @Rule(OR(Pregunta(tipo_materia_directo=L('nq')), Pregunta(tipo_materia=L('nq'))), Pregunta(usa_resumenes='s'), Pregunta(planifica_estudio='s'), NOT(Pregunta(finalizada_m13=True)), salience=20)
    def m13_conclusion(self):
        self.inference_path.append("¬Q = Materia teórica, A15 = Usa resúmenes, m12 = Planifica estudio → m13 = Preparación óptima")
        conclusion = {
            "title": "✨ RECOMENDACIÓN PRINCIPAL (Preparación óptima)",
            "text": "Como la materia es teórica y necesita comprensión conceptual, usar resúmenes y esquemas junto con una buena planificación de estudio te permite llegar mucho mejor preparado al examen teórico."
        }
        self.conclusions.append(conclusion)
        self.declare(Pregunta(finalizada_m13=True))

# --- 4. Interfaz Gráfica (Tkinter) ---

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("🧠 Sistema Experto de Vida Universitaria")
        self.root.geometry("750x700") 
        self.radiobutton_vars = {} 
        self.vida_univ_image = None
        
        # Centrar la ventana en la pantalla
        self.center_window() 
        # Centrar la ventana en la pantalla
        self.center_window()
        
        # Carga y preparación de la imagen (requiere Pillow)
        try:
            image_path = "img/vida-univ.JPEG"
            original_image = Image.open(image_path)
            
            # Redimensionar la imagen para que encaje bien (450px de ancho)
            width, height = original_image.size
            new_width = 750
            new_height = int(new_width * height / width)
            resized_image = original_image.resize((new_width, new_height))
            
            self.vida_univ_image = ImageTk.PhotoImage(resized_image)
            self.image_loaded = True
        except FileNotFoundError:
            try:
                placeholder_text = "Vida Universitaria"
                placeholder_image = Image.new('RGB', (450, 250), color = '#e0e0e0')
                from PIL import ImageDraw, ImageFont
                draw = ImageDraw.Draw(placeholder_image)
                try:
                    font = ImageFont.truetype("arial.ttf", 30)                 
                except IOError:
                    font = ImageFont.load_default()
                    
                text_bbox = draw.textbbox((0, 0), placeholder_text, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
                
                x = (450 - text_width) / 2
                y = (250 - text_height) / 2
                
                draw.text((x, y), placeholder_text, fill=(50, 50, 50), font=font)
                
                self.vida_univ_image = ImageTk.PhotoImage(placeholder_image)
                print(f"Advertencia: No se encontró la imagen en la ruta: {image_path}. Usando imagen de placeholder.")
                self.image_loaded = True
            except Exception as e:
                print(f"Error al generar la imagen de placeholder: {e}")
                self.image_loaded = False
        except ImportError:
             print("Advertencia: La librería 'Pillow' (PIL) no está instalada. No se puede cargar la imagen JPEG. Usa 'pip install Pillow'.")
             self.image_loaded = False
        except Exception as e:
            print(f"Error al cargar la imagen: {e}")
            self.image_loaded = False

        # Estilo
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("TFrame", background="#f5f5f5")
        self.style.configure("TLabel", background="#f5f5f5", font=('Helvetica', 12))
        self.style.configure("TButton", font=('Helvetica', 11, 'bold'), padding=12, background="#005A9C", foreground="white")
        self.style.map("TButton", background=[('active', '#007BBF')])
        
        # Contenedor principal centrado
        self.main_frame = ttk.Frame(root, padding="2")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S)) 
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)

        # Título centrado
        title_frame = ttk.Frame(self.main_frame)
        title_frame.grid(row=0, column=0, pady=(10, 20), sticky='ew')
        title_frame.columnconfigure(0, weight=1)
        
        ttk.Label(title_frame, text="Vida Universitaria", 
                  font=('arial.ttf', 30, 'bold underline'), foreground='#005A9C',
                  justify=tk.CENTER).grid(row=0, column=0)
        
        # Marco para contenido (preguntas/conclusiones) - centrado
        self.content_frame = ttk.Frame(self.main_frame, padding="1", relief="groove", borderwidth=2)
        self.content_frame.grid(row=1, column=0, pady=15, sticky="ew")
        self.content_frame.columnconfigure(0, weight=1)

        # Inicialización de la etiqueta de contenido - centrada
        if self.image_loaded:
            self.question_label = ttk.Label(self.content_frame, image=self.vida_univ_image)
        else:
            self.question_label = ttk.Label(self.content_frame, text="Presiona 'Iniciar Consulta' para comenzar.", 
                                            wraplength=500, justify=tk.CENTER, font=('Helvetica', 12, 'italic'))
        
        self.question_label.grid(row=0, column=0, pady=2, sticky="ew")
        
        # Marco para botones de respuesta - centrado
        self.button_frame = ttk.Frame(self.content_frame)
        self.button_frame.grid(row=1, column=0, pady=5)
        
        # Botón de control - centrado
        button_container = ttk.Frame(self.main_frame)
        button_container.grid(row=2, column=0, pady=20)
        
        self.control_button = ttk.Button(button_container, text="Iniciar Consulta", 
                                        command=self.start_consultation, width=20)
        self.control_button.pack()

        self.engine = None
    
    def center_window(self):
        """Centra la ventana en la pantalla"""
        self.root.update_idletasks()
        width = 750
        height = 800
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def clear_content_frame(self):
        self.question_label.config(text="", image="") 
        
        for widget in self.content_frame.winfo_children():
            if widget != self.question_label:
                widget.destroy()
        
        # Recrear el marco de botones centrado
        self.button_frame = ttk.Frame(self.content_frame)
        self.button_frame.grid(row=1, column=0, pady=15)
        
        self.radiobutton_vars = {}

    def start_consultation(self):
        self.clear_content_frame()
        self.question_label.config(text="Iniciando el Sistema Experto...", image="")
        self.control_button.config(text="Reiniciar Consulta", command=self.reset_consultation)
        
        self.engine = SistemaEstudioGUI(self.display_content)
        self.engine.reset()
        
        self.root.after(100, self.engine.run)

    def reset_consultation(self):
        if self.engine:
            self.engine.reset()
        
        self.clear_content_frame()
        
        if self.image_loaded:
            self.question_label.config(image=self.vida_univ_image, text="")
        else:
            self.question_label.config(
                text="Presiona 'Iniciar Consulta' para comenzar.",
                image="",
                wraplength=500, 
                justify=tk.CENTER, 
                font=('Helvetica', 12, 'italic')
            )

        self.control_button.config(text="Iniciar Consulta", command=self.start_consultation)

    def display_content(self, question=None, options=None, fact_name=None, message=None, conclusions=None, is_final=False, simultaneous_questions=None):
        self.clear_content_frame()

        if question and options:
            self.question_label.config(text=question, font=('Helvetica', 14, 'bold'), wraplength=600, justify=tk.CENTER)
            
            # Determinar el ancho máximo necesario basado en el texto más largo
            max_text_length = max(len(value) for value in options.values())
            # Ajustar el ancho del botón según el texto (mínimo 25, máximo 45)
            button_width = min(max(25, max_text_length + 5), 45)
            
            # Si hay más de 2 opciones o textos muy largos, apilar verticalmente
            if len(options) > 2 or max_text_length > 35:
                pack_side = tk.TOP
                fill_option = tk.X
            else:
                pack_side = tk.LEFT
                fill_option = None
            
            # Centrar los botones
            for key, value in options.items():
                button = ttk.Button(self.button_frame, text=value, 
                                    command=lambda k=key: self.engine.handle_answer(k))
                if fill_option:
                    button.pack(side=pack_side, padx=15, pady=8, fill=fill_option)
                else:
                    button.pack(side=pack_side, padx=15, pady=10)
            
            self.control_button.master.grid_remove() 

        elif conclusions:
            self.question_label.config(text="¡Proceso completado!", font=('Helvetica', 16, 'bold'), foreground='#005A9C')
            
            # Diccionario para mapear claves de hecho a etiquetas amigables
            friendly_fact_names = {
                'via_consulta': 'Consulta',
                'modalidad': 'Modalidad de Examen',
                'parciales': 'Tiene Parciales Anteriores',
                'estudiar_temas_principales': 'Estudia Temas Principales',
                'practicar_exposicion': 'Practica Exposición',
                'exponer_continuo': 'Expone Continuamente',
                'tipo_materia_directo': 'Tipo de Materia',
                'resuelve_ejercicios': 'Resuelve Ejercicios',
                'verifica_gpt': 'Verifica con IA',
                'explica_companeros': 'Explica a Compañeros',
                'usa_resumenes': 'Usa Resúmenes',
                'planifica_estudio': 'Planifica Estudio',
            }
            
            # --- 1. CUADRO SUPERIOR: Base de Hechos ---
            hechos_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1, style="Fact.TFrame")
            hechos_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=10) 
            
            self.style.configure("Fact.TFrame", background="#FFFBEB") 
            self.style.configure("Fact.TLabel", background="#FFFBEB", font=('Helvetica', 9))
            
            ttk.Label(hechos_frame, text="Base de Hechos (Hechos Declarados)", 
                      font=('Helvetica', 10, 'bold'), background="#FDE6BE",
                      padding=5).pack(fill='x')
            
            hechos_list = []
            for key, value in self.engine.declared_facts.items():
                friendly_name = friendly_fact_names.get(key, key)
                
                # Mapear valores de respuesta a un formato más legible
                if value == 'w':
                    val_str = 'Escrito (w)'
                elif value == 'u':
                    val_str = 'Oral (u)'
                elif value == 'm':
                    val_str = 'Modalidad (m)'
                elif value == 't':
                    val_str = 'Materia (t)'
                elif value == 's':
                    val_str = 'Sí (s)'
                elif value == 'n':
                    val_str = 'No (n)'
                elif value == 'q':
                    val_str = 'Práctica (q)'
                elif value == 'nq':
                    val_str = 'Teórica (nq)'
                else:
                    val_str = str(value)

                hechos_list.append(f"• **{friendly_name}**: {val_str}")
            
            if not hechos_list:
                hechos_text = "No se declararon hechos clave para la recomendación."
            else:
                hechos_text = "\n".join(hechos_list)
            
            ttk.Label(hechos_frame, text=hechos_text, 
                      wraplength=550, justify=tk.LEFT, background="#FFFBEB",
                      padding=10, font=('Helvetica', 9)).pack(fill='x')
            
            # --- 2. CUADRO INTERMEDIO: Reglas Involucradas ---
            reglas_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1, style="Rule.TFrame")
            reglas_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=10) 
            
            self.style.configure("Rule.TFrame", background="#FFFBEB") 
            self.style.configure("Rule.TLabel", background="#FFFBEB", font=('Helvetica', 9))
            
            ttk.Label(reglas_frame, text="Ruta de Inferencia (Reglas Aplicadas)", 
                      font=('Helvetica', 10, 'bold'), background="#FDE6BE",
                      padding=5).pack(fill='x')
            
            reglas_text = "\n".join(f"• {regla}" for regla in self.engine.inference_path)
            ttk.Label(reglas_frame, text=reglas_text, 
                      wraplength=550, justify=tk.LEFT, background="#FFFBEB",
                      padding=10, font=('Helvetica', 9)).pack(fill='x')
            
            # --- 3. CUADRO INFERIOR: Estrategias Encontradas ---
            estrategias_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1, style="Strategy.TFrame")
            estrategias_frame.grid(row=3, column=0, sticky="ew", padx=5, pady=10) 
            
            self.style.configure("Strategy.TFrame", background="#E6F0FF")
            self.style.configure("Strategy.TLabel", background="#E6F0FF", font=('Helvetica', 9))
            
            ttk.Label(estrategias_frame, text="¡Estrategias encontradas!", 
                      font=('Helvetica', 12, 'bold'), foreground="#003366", background="#CCE0FF",
                      padding=5).pack(fill='x')
            
            for i, conc in enumerate(conclusions):
                if "RIESGO" in conc['title'] or "ADVERTENCIA" in conc['title'] or "FRACASO" in conc['title']:
                    title_color = '#CC0000'
                elif "PRINCIPAL" in conc['title']:
                    title_color = '#006600'
                else:
                    title_color = '#005A9C'

                sep = "\n\n" if i > 0 else ""
                
                ttk.Label(estrategias_frame, text=f"{sep}{conc['title']}", 
                          font=('Helvetica', 11, 'bold'), foreground=title_color, background="#E6F0FF",
                          justify=tk.LEFT, padding=(10, 5, 10, 0)).pack(fill='x')

                ttk.Label(estrategias_frame, text=conc['text'], 
                          wraplength=550, justify=tk.LEFT, background="#E6F0FF",
                          padding=(10, 0, 10, 10), font=('Helvetica', 10)).pack(fill='x')
            
            self.control_button.master.grid()
            self.control_button.config(text="Reiniciar Consulta", command=self.reset_consultation)
            
            if self.button_frame.winfo_exists():
                self.button_frame.destroy()

    def submit_simultaneous_answers(self):
        pass

# --- Ejecutar la aplicación ---
if __name__ == "__main__":
    root = tk.Tk()
    root.title("🧠 Sistema Experto de Estudio")
    app = App(root)
    root.mainloop()