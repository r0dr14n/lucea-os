/* Complemento de Vidra para Wayfire.
 *
 *  - Cristal: desenfoque con refracción y luz en los bordes para los paneles.
 *  - Animación «muelle» para abrir, cerrar y minimizar ventanas.
 *  - Animación «puntos»: la ventana se forma punto a punto, desde el centro o desde su icono.
 *  - Método IPC «vidra/destino», que dice a qué icono del dock va cada ventana.
 *
 * El nodo de desenfoque y el algoritmo Kawase derivan del complemento «blur» de Wayfire:
 *   Copyright (c) 2018 Ilia Bozhinov, Scott Moreau. Licencia MIT.
 */
#include <algorithm>
#include <cmath>
#include <functional>
#include <list>
#include <memory>
#include <wayfire/bindings-repository.hpp>
#include <wayfire/config/types.hpp>
#include <wayfire/core.hpp>
#include <wayfire/geometry.hpp>
#include <wayfire/matcher.hpp>
#include <wayfire/opengl.hpp>
#include <wayfire/output.hpp>
#include <wayfire/plugin.hpp>
#include <wayfire/plugins/animate/animate.hpp>
#include <wayfire/plugins/blur/blur.hpp>
#include <wayfire/plugins/common/shared-core-data.hpp>
#include <wayfire/plugins/ipc/ipc-helpers.hpp>
#include <wayfire/plugins/ipc/ipc-method-repository.hpp>
#include <wayfire/region.hpp>
#include <wayfire/scene-render.hpp>
#include <wayfire/scene.hpp>
#include <wayfire/signal-definitions.hpp>
#include <wayfire/signal-provider.hpp>
#include <wayfire/toplevel-view.hpp>
#include <wayfire/util/duration.hpp>
#include <wayfire/view-transform.hpp>
#include <wayfire/view.hpp>
#include <wayfire/window-manager.hpp>

static const char *cristal_vertex_shader =
    R"(
#version 100
attribute highp vec2 position;
attribute highp vec2 uv_in;
varying highp vec2 uvpos[2];
uniform highp mat4 mvp;
uniform highp mat4 background_uv_matrix;

void main() {
    gl_Position = mvp * vec4(position, 0.0, 1.0);
    uvpos[0] = uv_in;
    uvpos[1] = vec4(background_uv_matrix * vec4(uv_in - 0.5, 0.0, 1.0)).xy + 0.5;
})";

/* El borde se busca en la propia transparencia del panel, así vale para cualquier forma:
 * se mira alrededor de cada punto cuánto panel hay y hacia dónde. */
static const char *cristal_fragment_shader =
    R"(
#version 100
@builtin_ext@
precision highp float;
@builtin@
uniform float sat;
uniform float alpha_threshold;
uniform sampler2D bg_texture;
uniform highp mat4 background_uv_matrix;
uniform vec2 tam;       // tamaño del panel en píxeles
uniform float lente;    // cuánto se dobla el fondo, en píxeles
uniform float ancho;    // ancho del borde, en píxeles
uniform float borde;    // fuerza de la luz del borde
uniform vec3 luz;
varying highp vec2 uvpos[2];

vec3 saturar(vec3 rgb)
{
    return mix(vec3(dot(rgb, vec3(0.2125, 0.7154, 0.0721))), rgb, sat);
}

float cubre(vec2 uv)
{
    vec2 dentro = step(vec2(0.0), uv) * step(uv, vec2(1.0));
    return dentro.x * dentro.y * clamp(get_pixel(clamp(uv, 0.0, 1.0)).a / alpha_threshold, 0.0, 1.0);
}

vec3 fondo(vec2 px)
{
    vec2 d = mat2(background_uv_matrix[0].xy, background_uv_matrix[1].xy) * (px / tam);
    return texture2D(bg_texture, uvpos[1] + d).rgb;
}

void main()
{
    vec4 wp = get_pixel(uvpos[0]);
    float aqui = clamp(wp.a / alpha_threshold, 0.0, 1.0);
    if (aqui <= 0.0) { gl_FragColor = wp; return; }

    vec3 detras;
    float brillo = 0.0;
    if (lente + borde > 0.0) {
        vec2 n = vec2(0.0);
        float suma = 0.0;
        for (int i = 0; i < 12; i++) {
            float a = float(i) * 0.5235988;
            vec2 dir = vec2(cos(a), sin(a));
            float c1 = cubre(uvpos[0] + dir * ancho / tam);
            float c2 = cubre(uvpos[0] + dir * ancho * 0.55 / tam);
            float c3 = cubre(uvpos[0] + dir * ancho * 0.2 / tam);
            suma += c1 + c2 + c3;
            n += dir * (c1 + c2 + c3);
        }
        float e = clamp((1.0 - suma / 36.0) * 2.0, 0.0, 1.0);   // 1 en el canto, 0 dentro
        n = n / max(length(n), 0.001);
        vec2 empuje = n * lente * e * e;
        detras = vec3(fondo(empuje * 1.10).r, fondo(empuje).g, fondo(empuje * 0.90).b);
        // Luz de arriba a la izquierda, con un reflejo más suave en el lado contrario
        float cara = dot(-n, normalize(vec2(-0.55, 0.85)));
        brillo = borde * smoothstep(0.45, 1.0, e) * (0.22 + 0.78 * max(cara, 0.0) + 0.35 * max(-cara, 0.0));
    } else {
        detras = fondo(vec2(0.0));
    }

    vec3 color = wp.rgb + (1.0 - wp.a) * aqui * saturar(detras);
    float alfa = wp.a + (1.0 - wp.a) * aqui;
    color += luz * brillo * aqui * (1.0 - color * 0.5);
    gl_FragColor = vec4(min(color, vec3(alfa)), alfa);
})";

static const char *kawase_vertex_shader =
    R"(
#version 100
attribute highp vec2 position;

varying highp vec2 uv;

void main() {
    gl_Position = vec4(position.xy, 0.0, 1.0);
    uv = (position.xy + vec2(1.0, 1.0)) / 2.0;
})";

static const char *kawase_fragment_shader_down =
    R"(
#version 100
precision highp float;

uniform float offset;
uniform vec2 halfpixel;
uniform sampler2D bg_texture;

varying highp vec2 uv;

void main()
{
    vec4 sum = texture2D(bg_texture, uv) * 4.0;
    sum += texture2D(bg_texture, uv - halfpixel.xy * offset);
    sum += texture2D(bg_texture, uv + halfpixel.xy * offset);
    sum += texture2D(bg_texture, uv + vec2(halfpixel.x, -halfpixel.y) * offset);
    sum += texture2D(bg_texture, uv - vec2(halfpixel.x, -halfpixel.y) * offset);
    gl_FragColor = sum / 8.0;
})";

static const char *kawase_fragment_shader_up =
    R"(
#version 100
precision highp float;

uniform float offset;
uniform vec2 halfpixel;
uniform sampler2D bg_texture;

varying highp vec2 uv;

void main()
{
    vec4 sum = texture2D(bg_texture, uv + vec2(-halfpixel.x * 2.0, 0.0) * offset);
    sum += texture2D(bg_texture, uv + vec2(-halfpixel.x, halfpixel.y) * offset) * 2.0;
    sum += texture2D(bg_texture, uv + vec2(0.0, halfpixel.y * 2.0) * offset);
    sum += texture2D(bg_texture, uv + vec2(halfpixel.x, halfpixel.y) * offset) * 2.0;
    sum += texture2D(bg_texture, uv + vec2(halfpixel.x * 2.0, 0.0) * offset);
    sum += texture2D(bg_texture, uv + vec2(halfpixel.x, -halfpixel.y) * offset) * 2.0;
    sum += texture2D(bg_texture, uv + vec2(0.0, -halfpixel.y * 2.0) * offset);
    sum += texture2D(bg_texture, uv + vec2(-halfpixel.x, -halfpixel.y) * offset) * 2.0;
    gl_FragColor = sum / 12.0;
})";

class cristal_t : public wf_blur_base
{
    wf::option_wrapper_t<double> lente{"vidra/lente"}, ancho{"vidra/ancho"}, borde{"vidra/borde"};
    wf::option_wrapper_t<wf::color_t> luz{"vidra/luz"};

  public:
    cristal_t() : wf_blur_base("kawase")
    {
        wf::gles::run_in_context_if_gles([&]
        {
            program[0].set_simple(OpenGL::compile_program(kawase_vertex_shader, kawase_fragment_shader_down));
            program[1].set_simple(OpenGL::compile_program(kawase_vertex_shader, kawase_fragment_shader_up));
            blend_program.free_resources();
            blend_program.compile(cristal_vertex_shader, cristal_fragment_shader);
        });
        auto repintar = [] ()
        {
            wf::scene::damage_node(wf::get_core().scene(), wf::get_core().scene()->get_bounding_box());
        };
        lente.set_callback(repintar);
        ancho.set_callback(repintar);
        borde.set_callback(repintar);
        luz.set_callback(repintar);
    }

    void preparar_lente(const wf::gles_texture_t& tex, wf::geometry_t caja)
    {
        wf::color_t c = luz;
        blend_program.use(tex.type);
        blend_program.uniform2f("tam", std::max((double)caja.width, 1.0), std::max((double)caja.height, 1.0));
        blend_program.uniform1f("lente", lente);
        blend_program.uniform1f("ancho", std::max(1.0, (double)ancho));
        blend_program.uniform1f("borde", borde);
        blend_program.uniform3f("luz", c.r, c.g, c.b);
        blend_program.deactivate();
    }

    int blur_fb0(const wf::region_t& blur_region, int width, int height) override
    {
        int iterations = iterations_opt;
        float offset = offset_opt;
        int sampleWidth, sampleHeight;

        /* Upload data to shader */
        static const float vertexData[] = {
            -1.0f, -1.0f,
            1.0f, -1.0f,
            1.0f, 1.0f,
            -1.0f, 1.0f
        };

        program[0].use(wf::TEXTURE_TYPE_RGBA);

        /* Downsample */
        program[0].attrib_pointer("position", 2, 0, vertexData);
        /* Disable blending, because we may have transparent background, which
         * we want to render on uncleared framebuffer */
        GL_CALL(glDisable(GL_BLEND));
        program[0].uniform1f("offset", offset);

        for (int i = 0; i < iterations; i++)
        {
            sampleWidth  = width / (1 << i);
            sampleHeight = height / (1 << i);

            auto region = blur_region * (1.0 / (1 << i));

            program[0].uniform2f("halfpixel",
                0.5f / sampleWidth, 0.5f / sampleHeight);
            render_iteration(region, fb[i % 2], fb[1 - i % 2], sampleWidth,
                sampleHeight);
        }

        program[0].deactivate();

        /* Upsample */
        program[1].use(wf::TEXTURE_TYPE_RGBA);
        program[1].attrib_pointer("position", 2, 0, vertexData);
        program[1].uniform1f("offset", offset);
        for (int i = iterations - 1; i >= 0; i--)
        {
            sampleWidth  = width / (1 << i);
            sampleHeight = height / (1 << i);

            auto region = blur_region * (1.0 / (1 << i));

            program[1].uniform2f("halfpixel",
                0.5f / sampleWidth, 0.5f / sampleHeight);
            render_iteration(region, fb[1 - i % 2], fb[i % 2], sampleWidth,
                sampleHeight);
        }

        /* Reset gl state */
        GL_CALL(glEnable(GL_BLEND));
        GL_CALL(glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA));

        program[1].deactivate();
        GL_CALL(glBindTexture(GL_TEXTURE_2D, 0));
        return 0;
    }

    int calculate_blur_radius() override
    {
        // La lente mira más allá del punto, así que necesita ese margen
        return std::pow(2, iterations_opt + 1) * offset_opt * degrade_opt + std::ceil(lente * 1.1);
    }
};

using blur_algorithm_provider =
    std::function<cristal_t*()>;

static int calculate_damage_padding(const wf::render_target_t& target, int blur_radius)
{
    float scale = target.scale;
    if (target.subbuffer)
    {
        const float subbox_scale_x = 1.0 * target.subbuffer->width / target.geometry.width;
        const float subbox_scale_y = 1.0 * target.subbuffer->height / target.geometry.height;
        scale *= std::max(subbox_scale_x, subbox_scale_y);
    }

    return std::ceil(blur_radius / scale);
}

namespace wf
{
namespace scene
{
class cristal_node_t : public transformer_base_node_t
{
  public:
    blur_algorithm_provider provider;
    cristal_node_t(blur_algorithm_provider provider) : transformer_base_node_t(false)
    {
        this->provider = provider;
    }

    std::string stringify() const override
    {
        return "vidra-cristal";
    }

    void gen_render_instances(std::vector<render_instance_uptr>& instances,
        damage_callback push_damage, wf::output_t *shown_on) override;

    struct saved_pixels_t
    {
        wf::auxilliary_buffer_t pixels;
        wf::region_t region;
        bool taken = false;
    };

    std::list<saved_pixels_t> saved_pixels;
    saved_pixels_t *acquire_saved_pixel_buffer()
    {
        auto it = std::find_if(saved_pixels.begin(), saved_pixels.end(),
            [] (const saved_pixels_t& buffer) { return !buffer.taken; });

        if (it != saved_pixels.end())
        {
            it->taken = true;
            return &(*it);
        }

        saved_pixels.emplace_back();
        saved_pixels.back().taken = true;
        return &saved_pixels.back();
    }

    void release_saved_pixel_buffer(saved_pixels_t *buffer)
    {
        buffer->taken = false;
    }
};

class blur_render_instance_t : public transformer_render_instance_t<cristal_node_t>
{
    cristal_node_t::saved_pixels_t *saved_pixels = nullptr;

  public:
    using transformer_render_instance_t::transformer_render_instance_t;
    bool is_fully_opaque(wf::regionf_t damage)
    {
        if (self->get_children().size() == 1)
        {
            if (auto opaque = dynamic_cast<opaque_region_node_t*>(self->get_children().front().get()))
            {
                return (damage ^ opaque->get_opaque_region()).empty();
            }
        }

        return false;
    }

    wf::regionf_t calculate_translucent_damage(const wf::render_target_t& target, wf::regionf_t damage)
    {
        if (self->get_children().size() == 1)
        {
            if (auto opaque = dynamic_cast<opaque_region_node_t*>(self->get_children().front().get()))
            {
                const int padding =
                    calculate_damage_padding(target, self->provider()->calculate_blur_radius());
                auto opaque_region = opaque->get_opaque_region();
                opaque_region.expand_edges(-padding);

                wf::regionf_t translucent_region = damage ^ opaque_region;
                return translucent_region;
            }
        }

        return damage;
    }

    void schedule_instructions(std::vector<render_instruction_t>& instructions,
        const wf::render_target_t& target, wf::regionf_t& damage) override
    {
        const int padding = calculate_damage_padding(target, self->provider()->calculate_blur_radius());
        auto bbox = self->get_bounding_box();

        // In order to render a part of the blurred background, we need to sample
        // from area which is larger than the damaged area. However, the edges
        // of the expanded area suffer from the same problem (e.g. the blurred
        // background has artifacts). The solution to this is to expand the
        // damage and keep a copy of the pixels where we redraw, but wouldn't
        // have redrawn if not for blur. After that, we copy those old areas
        // back to the destination framebuffer, giving the illusion that they
        // were never damaged.
        auto padded_region = damage & bbox;

        if (is_fully_opaque(padded_region & target.geometry) && target.is_integer_scale())
        {
            // If there are no regions to blur, we can directly render them.
            // However, on non-integer scale, rendering with a transformer vs rendering without one may
            // align subsurfaces in a different way due to rounding.
            //
            // As a result, we can apply this optimization only when the target is integer scaled.
            for (auto& ch : this->children)
            {
                ch->schedule_instructions(instructions, target, damage);
            }

            return;
        }

        padded_region.expand_edges(padding);
        padded_region &= bbox;

        // Don't forget to keep expanded damage within the bounds of the render
        // target, otherwise we may be sampling from outside of it (undefined
        // contents).
        padded_region &= target.geometry;

        // Actual region which will be repainted by this render instance.
        wf::regionf_t we_repaint = padded_region;

        this->saved_pixels   = self->acquire_saved_pixel_buffer();
        saved_pixels->region =
            target.framebuffer_region_from_geometry_region(padded_region) ^
            target.framebuffer_region_from_geometry_region(damage);

        // Nodes below should re-render the padded areas so that we can sample from them
        damage |= padded_region;

        saved_pixels->pixels.allocate(target.get_size());

        wf::gles::run_in_context_if_gles([&]
        {
            GLuint target_fb = wf::gles::ensure_render_buffer_fb_id(target);

            wf::gles::bind_render_buffer(saved_pixels->pixels.get_renderbuffer());
            GL_CALL(glBindFramebuffer(GL_READ_FRAMEBUFFER, target_fb));

            /* Copy pixels in padded_region from target_fb to saved_pixels. */
            for (const auto& box : saved_pixels->region)
            {
                GL_CALL(glBlitFramebuffer(
                    box.x1, box.y1,
                    box.x2, box.y2,
                    box.x1, box.y1,
                    box.x2, box.y2,
                    GL_COLOR_BUFFER_BIT, GL_LINEAR));
            }
        });

        instructions.push_back(render_instruction_t{
                    .instance = this,
                    .target   = target,
                    .damage   = we_repaint,
                });
    }

    void render(const wf::scene::render_instruction_t& data) override
    {
        auto bounding_box = self->get_bounding_box();
        data.pass->custom_gles_subpass([&]
        {
            wf::dimensionsf_t render_size;
            auto contents = get_texture(data.target.scale, &render_size);

            auto tex = wf::gles_texture_t{contents};
            if (!data.damage.empty())
            {
                auto translucent_damage = calculate_translucent_damage(data.target, data.damage);
                self->provider()->prepare_blur(data.target, translucent_damage);

                wf::geometry_t render_geometry = wf::construct_box(wf::origin(bounding_box), render_size);
                render_geometry = data.target.aligned_geometry_from_geometry_box(render_geometry);
                self->provider()->preparar_lente(tex, render_geometry);
                self->provider()->render(tex, render_geometry, data.damage, data.target, data.target);
            }

            GL_CALL(glDisable(GL_SCISSOR_TEST));

            GLuint saved_fb = wf::gles::ensure_render_buffer_fb_id(saved_pixels->pixels.get_renderbuffer());
            wf::gles::bind_render_buffer(data.target);
            // Setup framebuffer I/O. target_fb contains the frame
            // rendered with expanded damage and artifacts on the edges.
            // saved_pixels has the the padded region of pixels to overwrite the
            // artifacts that blurring has left behind.
            GL_CALL(glBindFramebuffer(GL_READ_FRAMEBUFFER, saved_fb));

            /* Copy pixels back from saved_pixels to target_fb. */
            for (const auto& box : saved_pixels->region)
            {
                GL_CALL(glBlitFramebuffer(
                    box.x1, box.y1,
                    box.x2, box.y2,
                    box.x1, box.y1,
                    box.x2, box.y2,
                    GL_COLOR_BUFFER_BIT, GL_LINEAR));
            }

            /* Reset stuff */
            saved_pixels->region.clear();
            self->release_saved_pixel_buffer(saved_pixels);
            saved_pixels = NULL;
        });
    }

    direct_scanout try_scanout(wf::output_t *output) override
    {
        // Enable direct scanout if it is possible
        return scene::try_scanout_from_list(children, output);
    }
};

void cristal_node_t::gen_render_instances(std::vector<render_instance_uptr>& instances,
    damage_callback push_damage, wf::output_t *shown_on)
{
    auto uptr =
        std::make_unique<blur_render_instance_t>(this, push_damage, shown_on);
    if (uptr->has_instances())
    {
        instances.push_back(std::move(uptr));
    }
}
}
}

/* ------------------------------------------------------------------ muelle */

class muelle_t : public wf::animate::animation_base_t
{
    class curva_t : public wf::animation::duration_t
    {
      public:
        using duration_t::duration_t;
        wf::animation::timed_transition_t alfa{*this}, escala{*this}, dx{*this}, dy{*this};
    };

    wayfire_view view;
    curva_t c;
    std::string nombre;

  public:
    void init(wayfire_view v, wf::animation_description_t dur, wf::animate::animation_type tipo) override
    {
        view = v;
        c    = curva_t(wf::create_option<wf::animation_description_t>(dur));
        c.alfa.set(0, 1);
        c.escala.set(0.72, 1);
        c.dx.set(0, 0);
        c.dy.set(0, 0);
        auto top = wf::toplevel_cast(view);
        if ((tipo & WF_ANIMATE_MINIMIZE_STATE_ANIMATION) && top)
        {
            auto h = top->get_minimize_hint();
            auto g = top->get_geometry();
            if ((h.width > 0) && (h.height > 0) && (g.width > 0) && (g.height > 0))
            {
                c.dx.set(h.x + h.width / 2.0 - g.x - g.width / 2.0, 0);
                c.dy.set(h.y + h.height / 2.0 - g.y - g.height / 2.0, 0);
                c.escala.set(std::min(1.0 * h.width / g.width, 1.0 * h.height / g.height), 1);
            }
        }

        if (tipo & WF_ANIMATE_HIDING_ANIMATION)
        {
            c.alfa.flip();
            c.escala.flip();
            c.dx.flip();
            c.dy.flip();
        }

        c.start();
        nombre = "vidra-muelle-" + std::to_string(tipo);
        view->get_transformed_node()->add_transformer(
            std::make_shared<wf::scene::view_2d_transformer_t>(view), wf::TRANSFORMER_HIGHLEVEL, nombre);
    }

    bool step() override
    {
        auto t = view->get_transformed_node()->get_transformer<wf::scene::view_2d_transformer_t>(nombre);
        if (!t)
        {
            return false;
        }

        float e = std::max(0.02, (double)c.escala);
        t->alpha   = std::clamp((float)(double)c.alfa * 1.6f, 0.0f, 1.0f);
        t->scale_x = e;
        t->scale_y = e;
        t->translation_x = (double)c.dx;
        t->translation_y = (double)c.dy;
        return c.running();
    }

    void reverse() override
    {
        c.reverse();
    }

    ~muelle_t()
    {
        view->get_transformed_node()->rem_transformer(nombre);
    }
};

/* ------------------------------------------------------------------ puntos */

static const char *puntos_vertex_shader =
    R"(
#version 100
attribute highp vec2 position;
attribute highp vec2 uv_in;
uniform mat4 matrix;
varying highp vec2 uv;

void main() {
    uv = uv_in;
    gl_Position = matrix * vec4(position, 0.0, 1.0);
})";

static const char *puntos_fragment_shader =
    R"(
#version 100
@builtin_ext@
@builtin@
precision highp float;
varying highp vec2 uv;
uniform vec2 tam;       // tamaño de la ventana en píxeles
uniform vec2 origen;    // de dónde sale, en píxeles
uniform float avance;   // de 0 a 1
uniform float celda;    // separación entre puntos
uniform vec3 acento;

void main()
{
    vec2 px = uv * tam;
    vec2 centro = (floor(px / celda) + 0.5) * celda;
    float lejos = max(max(length(origen), length(tam - origen)),
        max(length(vec2(origen.x, tam.y - origen.y)), length(vec2(tam.x - origen.x, origen.y))));
    // La onda llega antes a lo cercano; cada punto crece hasta juntarse con sus vecinos
    float aqui = clamp((avance * 1.75 - length(centro - origen) / lejos) / 0.75, 0.0, 1.0);
    float radio = aqui * 0.78 * celda;
    float dentro = 1.0 - smoothstep(radio - 1.0, radio + 0.5, length(px - centro));
    if (aqui >= 0.999) { dentro = 1.0; }
    vec4 fino = get_pixel(uv);
    vec4 basto = get_pixel(clamp(centro / tam, 0.0, 1.0));
    vec4 color = mix(basto, fino, smoothstep(0.45, 0.95, aqui));
    // El frente de la onda se enciende un instante
    float frente = (1.0 - smoothstep(0.10, 0.42, aqui)) * step(0.02, aqui);
    color.rgb = mix(color.rgb, acento * color.a, frente);
    gl_FragColor = color * dentro;
})";

class puntos_nodo_t : public wf::scene::view_2d_transformer_t
{
  public:
    OpenGL::program_t programa;
    float avance = 0;
    wf::pointf_t origen{0, 0};
    wf::color_t acento;

    class instancia_t : public wf::scene::transformer_render_instance_t<puntos_nodo_t>
    {
      public:
        using transformer_render_instance_t::transformer_render_instance_t;

        void schedule_instructions(std::vector<wf::scene::render_instruction_t>& instructions,
            const wf::render_target_t& target, wf::regionf_t& damage) override
        {
            instructions.push_back(wf::scene::render_instruction_t{
                        .instance = this,
                        .target   = target,
                        .damage   = damage & self->get_bounding_box(),
                    });
        }

        void transform_damage_region(wf::regionf_t& damage) override
        {
            damage |= self->get_children_bounding_box();
        }

        void render(const wf::scene::render_instruction_t& data) override
        {
            auto caja = self->get_children_bounding_box();
            const float x = caja.x, y = caja.y, w = caja.width, h = caja.height;
            const float uv[]  = {0, 0, 1, 0, 1, 1, 0, 1};
            const float pos[] = {x, y + h, x + w, y + h, x + w, y, x, y};
            auto tex = wf::gles_texture_t{this->get_texture(data.target.scale)};
            data.pass->custom_gles_subpass(data.target, [&]
            {
                auto& p = self->programa;
                p.use(wf::TEXTURE_TYPE_RGBA);
                p.uniformMatrix4f("matrix", wf::gles::render_target_orthographic_projection(data.target));
                p.attrib_pointer("position", 2, 0, pos);
                p.attrib_pointer("uv_in", 2, 0, uv);
                p.uniform2f("tam", std::max(w, 1.0f), std::max(h, 1.0f));
                p.uniform2f("origen", self->origen.x - x, h - (self->origen.y - y));
                p.uniform1f("avance", self->avance);
                p.uniform1f("celda", 16.0f);
                p.uniform3f("acento", self->acento.r, self->acento.g, self->acento.b);
                p.set_active_texture(tex);
                GL_CALL(glEnable(GL_BLEND));
                GL_CALL(glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA));
                wf::gles::for_each_scissor_rect(data.target, data.damage, [&]
                {
                    GL_CALL(glDrawArrays(GL_TRIANGLE_FAN, 0, 4));
                });
                p.deactivate();
            });
        }
    };

    puntos_nodo_t(wayfire_view view) : view_2d_transformer_t(view)
    {
        wf::gles::run_in_context_if_gles([&] { programa.compile(puntos_vertex_shader, puntos_fragment_shader); });
    }

    void gen_render_instances(std::vector<wf::scene::render_instance_uptr>& instances,
        wf::scene::damage_callback push_damage, wf::output_t *shown_on) override
    {
        instances.push_back(std::make_unique<instancia_t>(this, push_damage, shown_on));
    }

    ~puntos_nodo_t()
    {
        wf::gles::run_in_context_if_gles([&] { programa.free_resources(); });
    }
};

class puntos_t : public wf::animate::animation_base_t
{
    wayfire_view view;
    wf::animation::simple_animation_t avance;
    std::string nombre;
    std::shared_ptr<puntos_nodo_t> nodo;
    wf::option_wrapper_t<wf::color_t> acento{"vidra/acento"};

  public:
    void init(wayfire_view v, wf::animation_description_t dur, wf::animate::animation_type tipo) override
    {
        view   = v;
        avance = wf::animation::simple_animation_t(wf::create_option<wf::animation_description_t>(dur));
        avance.animate(0, 1);
        if (tipo & WF_ANIMATE_HIDING_ANIMATION)
        {
            avance.flip();
        }

        nodo = std::make_shared<puntos_nodo_t>(view);
        nodo->acento = acento;
        auto caja = view->get_transformed_node()->get_bounding_box();
        nodo->origen = {caja.x + caja.width / 2.0, caja.y + caja.height / 2.0};
        auto top = wf::toplevel_cast(view);
        if ((tipo & WF_ANIMATE_MINIMIZE_STATE_ANIMATION) && top)
        {
            auto h = top->get_minimize_hint();
            if ((h.width > 0) && (h.height > 0))
            {
                nodo->origen = {h.x + h.width / 2.0, h.y + h.height / 2.0};
            }
        }

        nombre = "vidra-puntos-" + std::to_string(tipo);
        view->get_transformed_node()->add_transformer(nodo, wf::TRANSFORMER_HIGHLEVEL, nombre);
    }

    bool step() override
    {
        view->get_transformed_node()->begin_transform_update();
        nodo->avance = std::clamp((float)(double)avance, 0.0f, 1.0f);
        view->get_transformed_node()->end_transform_update();
        return avance.running();
    }

    void reverse() override
    {
        avance.reverse();
    }

    ~puntos_t()
    {
        view->get_transformed_node()->rem_transformer(nombre);
    }
};

/* ------------------------------------------------------------- complemento */

class vidra_plugin_t : public wf::plugin_interface_t
{
    wf::view_matcher_t para{"vidra/para"};
    wf::option_wrapper_t<std::string> para_texto{"vidra/para"};
    wf::option_wrapper_t<wf::animation_description_t> muelle{"vidra/muelle"};
    wf::option_wrapper_t<wf::animation_description_t> puntos{"vidra/puntos"};
    wf::option_wrapper_t<std::string> abrir{"vidra/abrir"};
    wf::view_matcher_t excepto{"vidra/excepto"};
    std::unique_ptr<cristal_t> cristal;
    wf::wl_idle_call revisar;

    wf::shared_data::ref_ptr_t<wf::animate::animate_effects_registry_t> efectos;
    wf::shared_data::ref_ptr_t<wf::ipc::method_repository_t> ipc;

    wf::signal::connection_t<wf::render_pass_begin_signal> al_pintar = [=, this] (wf::render_pass_begin_signal *ev)
    {
        ev->damage.expand_edges(calculate_damage_padding(ev->pass.get_target(), cristal->calculate_blur_radius()));
        ev->damage &= ev->pass.get_target().geometry;
    };

    wf::signal::connection_t<wf::view_mapped_signal> al_abrir = [=, this] (wf::view_mapped_signal *ev)
    {
        ajustar(ev->view);
        agrandar(wf::toplevel_cast(ev->view));
    };

    /* Las ventanas principales se abren maximizadas o a pantalla completa, según se elija.
     * Los diálogos y las ventanas de tamaño fijo se quedan como están. */
    void agrandar(wayfire_toplevel_view view)
    {
        std::string modo = abrir;
        if ((modo == "normal") || !view || view->parent || !view->get_output() ||
            view->pending_fullscreen() || excepto.matches(view))
        {
            return;
        }

        auto min = view->toplevel()->get_min_size();
        auto max = view->toplevel()->get_max_size();
        if ((max.width > 0) && (max.height > 0) && (max.width <= min.width) && (max.height <= min.height))
        {
            return;
        }

        if (modo == "completa")
        {
            wf::get_core().default_wm->fullscreen_request(view, view->get_output(), true);
        } else if (view->pending_tiled_edges() != wf::TILED_EDGES_ALL)
        {
            wf::get_core().default_wm->tile_request(view, wf::TILED_EDGES_ALL);
        }
    }

    void ajustar(wayfire_view view)
    {
        auto nodo  = view->get_transformed_node();
        bool tiene = nodo->get_transformer<wf::scene::cristal_node_t>() != nullptr;
        bool toca  = cristal && view->is_mapped() && para.matches(view);
        if (toca && !tiene)
        {
            nodo->add_transformer(std::make_shared<wf::scene::cristal_node_t>([=, this] () { return cristal.get(); }),
                wf::TRANSFORMER_BLUR);
        } else if (!toca && tiene)
        {
            nodo->rem_transformer<wf::scene::cristal_node_t>();
        }
    }

    wf::ipc::method_callback destino = [=, this] (wf::json_t d) -> wf::json_t
    {
        auto view = wf::toplevel_cast(wf::ipc::find_view_by_id(wf::ipc::json_get_uint64(d, "id")));
        if (!view)
        {
            return wf::ipc::json_error("no existe esa ventana");
        }

        view->set_minimize_hint({
            (int)wf::ipc::json_get_int64(d, "x"), (int)wf::ipc::json_get_int64(d, "y"),
            (int)wf::ipc::json_get_int64(d, "width"), (int)wf::ipc::json_get_int64(d, "height")});
        return wf::ipc::json_ok();
    };

  public:
    void init() override
    {
        ipc->register_method("vidra/destino", destino);
        efectos->register_effect("muelle", {
            .generator = [] { return std::make_unique<muelle_t>(); },
            .default_duration = [=, this] () -> std::optional<wf::animation_description_t> { return muelle.value(); },
        });

        if (wf::get_core().is_gles2())
        {
            efectos->register_effect("puntos", {
                .generator = [] { return std::make_unique<puntos_t>(); },
                .default_duration = [=, this] () -> std::optional<wf::animation_description_t> { return puntos.value(); },
            });
        }

        wf::get_core().connect(&al_abrir);
        if (!wf::get_core().is_gles2())
        {
            LOGE("vidra: el cristal necesita GLES2");
            return;
        }

        cristal = std::make_unique<cristal_t>();
        wf::get_core().connect(&al_pintar);
        para_texto.set_callback([=, this] () { revisar.run_once([=, this] () { ajustar_todas(); }); });
        ajustar_todas();
    }

    void ajustar_todas()
    {
        for (auto& view : wf::get_core().get_all_views())
        {
            ajustar(view);
        }
    }

    void fini() override
    {
        ipc->unregister_method("vidra/destino");
        efectos->unregister_effect("muelle");
        efectos->unregister_effect("puntos");
        for (auto& view : wf::get_core().get_all_views())
        {
            view->get_transformed_node()->rem_transformer<wf::scene::cristal_node_t>();
        }

        cristal.reset();
    }
};

DECLARE_WAYFIRE_PLUGIN(vidra_plugin_t);
